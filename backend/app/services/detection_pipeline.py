"""Wires every earlier phase together: feature extraction -> rule + ML
detection -> deduction -> risk scoring -> incident correlation. This is the
single entry point the simulator (Phase 17) and, later, live capture
(Phase 18) both call — neither bypasses the real pipeline to fake a result.
"""

import logging
from datetime import datetime

from sqlalchemy.orm import Session

from app.deduction.engine import DeductionInput, deduce
from app.detection.engine import RuleEngine
from app.detection.rules.base import RuleContext
from app.ml.inference import run_ml_detection
from app.models.detection import DetectionEvent
from app.models.enums import DetectionMethod, DetectionStatus, Severity, TrafficSource
from app.models.flow import NetworkFlow
from app.models.incident import Incident
from app.models.prediction import ModelPrediction
from app.risk.scoring import calculate_risk
from app.services import device_tracking, incident_management
from app.services.feature_extraction import FlowLike, extract_features

logger = logging.getLogger(__name__)

CORRELATION_WINDOW_SECONDS = 300.0
_SEVERITY_ORDER = [Severity.LOW, Severity.MEDIUM, Severity.HIGH, Severity.CRITICAL]


def process_window(
    db: Session,
    source_ip: str,
    flows: list[FlowLike],
    window_seconds: float,
    observed_at: datetime,
    baseline_packets_per_second: float | None = None,
    baseline_bytes_per_second: float | None = None,
    traffic_source: TrafficSource = TrafficSource.SIMULATED,
) -> Incident | None:
    """Process one window of a single source's flows. Every flow is
    persisted to network_flows regardless of outcome — Network Activity
    should show all traffic, not just what got flagged. Returns the
    Incident the traffic was attributed to, or None if nothing was
    suspicious."""
    device_tracking.upsert_device(db, source_ip, observed_at)
    for destination_ip in {f.destination_ip for f in flows}:
        device_tracking.upsert_device(db, destination_ip, observed_at)

    flow_rows = _persist_flows(db, source_ip, flows, observed_at, traffic_source)
    representative_flow_id = flow_rows[0].id if flow_rows else None

    features = extract_features(flows, window_seconds)
    context = RuleContext(
        features=features,
        baseline_packets_per_second=baseline_packets_per_second,
        baseline_bytes_per_second=baseline_bytes_per_second,
    )

    rule_matches = RuleEngine().evaluate(context)
    ml_result = run_ml_detection(features)

    # Historical signal for the deduction engine: how much prior detection
    # activity has this source already generated?
    recent_count = db.query(DetectionEvent).filter(DetectionEvent.source_ip == source_ip).count()

    deduction = deduce(
        DeductionInput(
            rule_matches=rule_matches,
            ml_classification=ml_result.classification,
            ml_anomaly=ml_result.anomaly,
            recent_related_detection_count=recent_count,
        )
    )
    if deduction is None:
        return None

    destination_ip = flows[-1].destination_ip if flows else "unknown"
    event_rows = _persist_detection_events(
        db, deduction, rule_matches, ml_result, source_ip, destination_ip, observed_at
    )

    if representative_flow_id is not None:
        _persist_model_predictions(db, ml_result, representative_flow_id, observed_at)

    incident, correlated_event_count = _attach_or_create_incident(
        db, deduction, source_ip, destination_ip, observed_at
    )

    risk = calculate_risk(
        severity=incident.severity,
        confidence=max(incident.confidence, deduction.confidence),
        detection_count=len(event_rows),
        affected_asset_count=len({f.destination_ip for f in flows}) or 1,
        anomaly_score=ml_result.anomaly.anomaly_score,
        correlated_event_count=correlated_event_count,
    )
    incident.risk_score = risk.score
    incident.confidence = max(incident.confidence, deduction.confidence)
    if _SEVERITY_ORDER.index(deduction.severity) > _SEVERITY_ORDER.index(incident.severity):
        incident.severity = deduction.severity
    db.commit()

    for row in event_rows:
        incident_management.add_evidence(
            db,
            incident,
            event_id=row.id,
            evidence_type=row.detection_method.value,
            description="; ".join(row.evidence or []),
        )

    return incident


def _persist_flows(
    db, source_ip: str, flows: list[FlowLike], observed_at: datetime, traffic_source: TrafficSource
) -> list[NetworkFlow]:
    rows = [
        NetworkFlow(
            timestamp=observed_at,
            source_ip=source_ip,
            destination_ip=f.destination_ip,
            source_port=f.source_port,
            destination_port=f.destination_port,
            protocol=f.protocol,
            packet_count=f.packet_count,
            byte_count=f.byte_count,
            duration=f.duration,
            connection_state=f.connection_state,
            source=traffic_source,
        )
        for f in flows
    ]
    db.add_all(rows)
    db.commit()
    for row in rows:
        db.refresh(row)
    return rows


def _persist_detection_events(
    db, deduction, rule_matches, ml_result, source_ip, destination_ip, observed_at
) -> list[DetectionEvent]:
    """One row per contributing rule match, or one row representing the
    ML-only finding when no rule fired — evidence always traces back to a
    concrete DetectionEvent for the incident evidence UI to link to."""
    rows = []
    if rule_matches:
        for match in rule_matches:
            rows.append(
                DetectionEvent(
                    timestamp=observed_at,
                    source_ip=source_ip,
                    destination_ip=destination_ip,
                    detection_type=match.category,
                    detection_method=DetectionMethod.RULE,
                    confidence=match.confidence,
                    severity=match.severity,
                    anomaly_score=ml_result.anomaly.anomaly_score,
                    status=DetectionStatus.NEW,
                    evidence=match.evidence,
                )
            )
    else:
        rows.append(
            DetectionEvent(
                timestamp=observed_at,
                source_ip=source_ip,
                destination_ip=destination_ip,
                detection_type=deduction.attack_type,
                detection_method=DetectionMethod.ML,
                confidence=deduction.confidence,
                severity=deduction.severity,
                anomaly_score=ml_result.anomaly.anomaly_score,
                status=DetectionStatus.NEW,
                evidence=deduction.reasons,
            )
        )

    db.add_all(rows)
    db.commit()
    for row in rows:
        db.refresh(row)
    return rows


def _persist_model_predictions(db, ml_result, flow_id: int, observed_at: datetime) -> None:
    # ponytail: only persisted when a deduction actually fires (this
    # function is only called from that path), not for every window of
    # every source — avoids an unbounded audit table nobody sized a
    # retention policy for. Call unconditionally per-flow if full ML
    # observability is ever required.
    db.add_all(
        [
            ModelPrediction(
                flow_id=flow_id,
                model_name=ml_result.classification.model_name,
                model_version=ml_result.classification.model_version,
                prediction=ml_result.classification.prediction,
                confidence=ml_result.classification.confidence,
                anomaly_score=ml_result.classification.anomaly_score,
                created_at=observed_at,
            ),
            ModelPrediction(
                flow_id=flow_id,
                model_name=ml_result.anomaly.model_name,
                model_version=ml_result.anomaly.model_version,
                prediction=ml_result.anomaly.prediction,
                confidence=ml_result.anomaly.confidence,
                anomaly_score=ml_result.anomaly.anomaly_score,
                created_at=observed_at,
            ),
        ]
    )
    db.commit()


def _attach_or_create_incident(
    db, deduction, source_ip, destination_ip, observed_at
) -> tuple[Incident, int]:
    existing = incident_management.find_open_incident_for_source(
        db, source_ip, observed_at, CORRELATION_WINDOW_SECONDS
    )
    if existing is not None:
        incident_management.touch_last_seen(db, existing, observed_at)
        correlated_event_count = (
            db.query(DetectionEvent).filter(DetectionEvent.source_ip == source_ip).count()
        )
        return existing, correlated_event_count

    incident = incident_management.create_incident(
        db,
        title=deduction.title,
        attack_type=deduction.attack_type,
        source=source_ip,
        target=destination_ip,
        severity=deduction.severity,
        confidence=deduction.confidence,
        risk_score=0.0,  # replaced by the caller once correlation count is known
        first_seen=observed_at,
        last_seen=observed_at,
    )
    return incident, 0
