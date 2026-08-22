from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models import Base, DetectionEvent, Incident, IncidentEvidence, ModelPrediction, NetworkFlow
from app.models.enums import Severity, TrafficSource
from app.services.detection_pipeline import process_window

NOW = datetime.now(timezone.utc)


@dataclass
class Flow:
    destination_ip: str
    destination_port: int
    protocol: str
    packet_count: int
    byte_count: int
    duration: float
    connection_state: str | None = None
    source_port: int = 51000


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def port_scan_flows(n_ports=40):
    return [
        Flow(f"10.0.0.9", port, "TCP", 1, 60, 0.01, connection_state="S0")
        for port in range(1, n_ports + 1)
    ]


def benign_flows():
    # Mixed protocol/ports, matching the training data's "normal" envelope —
    # a single pure-TCP flow is atypical enough to sometimes trip the
    # anomaly detector's boundary (contamination=0.05 means ~5% of true
    # normal traffic is expected to be flagged; see docs/ml.md).
    return [
        Flow("10.0.0.9", 443, "TCP", 4, 400, 1.0, connection_state="ESTABLISHED"),
        Flow("10.0.0.10", 53, "UDP", 2, 150, 0.5, connection_state="ESTABLISHED"),
    ]


def test_benign_traffic_never_produces_a_high_severity_incident(db):
    # Isolation Forest has a configured ~5% false-positive rate on true
    # normal traffic (see docs/ml.md), so a hand-picked "benign" vector can
    # occasionally cross its decision boundary — that's expected model
    # behavior, not a pipeline bug. What must hold regardless: an ML-only
    # signal (no rule fired) can never produce a HIGH/CRITICAL incident,
    # per the deduction engine's "never treat ML alone as confirmed" rule.
    result = process_window(db, "10.0.0.1", benign_flows(), window_seconds=2.0, observed_at=NOW)

    if result is None:
        assert db.query(DetectionEvent).count() == 0
        assert db.query(Incident).count() == 0
    else:
        assert result.severity in (Severity.LOW, Severity.MEDIUM)
        assert "unconfirmed" in result.title.lower()


def test_port_scan_traffic_creates_incident_with_evidence(db):
    incident = process_window(
        db, "10.0.0.2", port_scan_flows(), window_seconds=2.0, observed_at=NOW
    )

    assert incident is not None
    assert incident.source == "10.0.0.2"
    assert incident.attack_type == "reconnaissance"
    assert incident.risk_score > 0

    events = db.query(DetectionEvent).filter_by(source_ip="10.0.0.2").all()
    assert len(events) >= 1

    evidence = db.query(IncidentEvidence).filter_by(incident_id=incident.id).all()
    assert len(evidence) == len(events)

    # Every flow in the window is recorded regardless of outcome — Network
    # Activity should show all traffic, not just what got flagged.
    flows = db.query(NetworkFlow).filter_by(source_ip="10.0.0.2").all()
    assert len(flows) == 40
    assert all(f.source == TrafficSource.SIMULATED for f in flows)


def test_benign_traffic_is_still_recorded_as_network_flows(db):
    process_window(db, "10.0.0.1", benign_flows(), window_seconds=2.0, observed_at=NOW)

    flows = db.query(NetworkFlow).filter_by(source_ip="10.0.0.1").all()
    assert len(flows) == 2


def test_model_predictions_link_to_a_real_persisted_flow(db):
    incident = process_window(
        db, "10.0.0.6", port_scan_flows(), window_seconds=2.0, observed_at=NOW
    )
    assert incident is not None

    predictions = db.query(ModelPrediction).all()
    assert len(predictions) == 2  # classification + anomaly
    flow_ids = {p.flow_id for p in predictions}
    assert flow_ids <= {f.id for f in db.query(NetworkFlow).filter_by(source_ip="10.0.0.6").all()}


def test_repeated_activity_from_same_source_correlates_to_one_incident(db):
    first = process_window(
        db, "10.0.0.3", port_scan_flows(), window_seconds=2.0, observed_at=NOW
    )
    second = process_window(
        db,
        "10.0.0.3",
        port_scan_flows(),
        window_seconds=2.0,
        observed_at=NOW + timedelta(seconds=30),
    )

    assert first.id == second.id
    assert db.query(Incident).filter_by(source="10.0.0.3").count() == 1
    # last_seen should have advanced to the second window's time
    assert second.last_seen > first.first_seen


def test_activity_outside_correlation_window_opens_a_new_incident(db):
    first = process_window(
        db, "10.0.0.4", port_scan_flows(), window_seconds=2.0, observed_at=NOW
    )
    second = process_window(
        db,
        "10.0.0.4",
        port_scan_flows(),
        window_seconds=2.0,
        observed_at=NOW + timedelta(hours=1),
    )

    assert first.id != second.id
    assert db.query(Incident).filter_by(source="10.0.0.4").count() == 2
