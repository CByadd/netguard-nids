import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.time import as_utc
from app.models.enums import IncidentStatus, Severity
from app.models.incident import Incident, IncidentEvidence

logger = logging.getLogger(__name__)


class InvalidStatusTransition(ValueError):
    pass


# Which status changes an investigator can make from each current status.
# Same-status "transitions" are always allowed as a no-op (see update_status).
ALLOWED_TRANSITIONS: dict[IncidentStatus, set[IncidentStatus]] = {
    IncidentStatus.NEW: {
        IncidentStatus.INVESTIGATING,
        IncidentStatus.CONFIRMED,
        IncidentStatus.FALSE_POSITIVE,
    },
    IncidentStatus.INVESTIGATING: {
        IncidentStatus.CONFIRMED,
        IncidentStatus.FALSE_POSITIVE,
        IncidentStatus.RESOLVED,
    },
    IncidentStatus.CONFIRMED: {IncidentStatus.RESOLVED, IncidentStatus.INVESTIGATING},
    IncidentStatus.RESOLVED: {IncidentStatus.INVESTIGATING},
    IncidentStatus.FALSE_POSITIVE: {IncidentStatus.INVESTIGATING},
}

OPEN_STATUSES = (IncidentStatus.NEW, IncidentStatus.INVESTIGATING, IncidentStatus.CONFIRMED)


def create_incident(
    db: Session,
    title: str,
    attack_type: str,
    source: str,
    target: str,
    severity: Severity,
    confidence: float,
    risk_score: float,
    first_seen: datetime,
    last_seen: datetime,
) -> Incident:
    now = datetime.now(timezone.utc)
    incident = Incident(
        incident_number="PENDING",  # replaced below once the id is known
        title=title,
        attack_type=attack_type,
        source=source,
        target=target,
        severity=severity,
        confidence=confidence,
        risk_score=risk_score,
        status=IncidentStatus.NEW,
        first_seen=first_seen,
        last_seen=last_seen,
        created_at=now,
        updated_at=now,
    )
    db.add(incident)
    db.flush()  # assigns incident.id without committing
    incident.incident_number = f"INC-{incident.id:05d}"
    db.commit()
    db.refresh(incident)
    logger.info(
        "Created incident %s (%s) severity=%s risk=%.1f",
        incident.incident_number,
        attack_type,
        severity.value,
        risk_score,
    )
    return incident


def add_evidence(
    db: Session,
    incident: Incident,
    event_id: int,
    evidence_type: str,
    description: str,
    weight: float = 1.0,
) -> IncidentEvidence:
    evidence = IncidentEvidence(
        incident_id=incident.id,
        event_id=event_id,
        evidence_type=evidence_type,
        description=description,
        weight=weight,
        created_at=datetime.now(timezone.utc),
    )
    db.add(evidence)
    db.commit()
    db.refresh(evidence)
    return evidence


def touch_last_seen(db: Session, incident: Incident, observed_at: datetime) -> None:
    """Extend an incident's activity window when a correlated event lands
    after its current last_seen."""
    if as_utc(observed_at) > as_utc(incident.last_seen):
        incident.last_seen = observed_at
        incident.updated_at = datetime.now(timezone.utc)
        db.commit()


def update_status(db: Session, incident: Incident, new_status: IncidentStatus) -> Incident:
    if new_status != incident.status and new_status not in ALLOWED_TRANSITIONS.get(
        incident.status, set()
    ):
        raise InvalidStatusTransition(
            f"Cannot move incident from {incident.status.value} to {new_status.value}"
        )

    old_status = incident.status
    incident.status = new_status
    incident.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(incident)

    # Status changes are recorded via structured logs (spec section 15)
    # rather than a dedicated history table — the schema (section 6) has
    # no such table, and application logs already capture who/what/when.
    logger.info(
        "Incident %s status changed: %s -> %s",
        incident.incident_number,
        old_status.value,
        new_status.value,
    )
    return incident


def find_open_incident_for_source(
    db: Session, source: str, observed_at: datetime, window_seconds: float
) -> Incident | None:
    """The correlation half of incident management: is there already an
    open incident for this source recent enough to attach new evidence to,
    or does this warrant a new incident?"""
    candidates = (
        db.query(Incident)
        .filter(Incident.source == source, Incident.status.in_(OPEN_STATUSES))
        .order_by(Incident.last_seen.desc())
        .all()
    )
    for incident in candidates:
        if abs((as_utc(observed_at) - as_utc(incident.last_seen)).total_seconds()) <= window_seconds:
            return incident
    return None
