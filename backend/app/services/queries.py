"""Read-only queries backing the REST API. Kept out of the route handlers
per the project's "no business logic in API routes" rule — routes just
parse params and shape a response.
"""

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.detection import DetectionEvent
from app.models.device import Device
from app.models.enums import DeviceStatus, IncidentStatus, Severity
from app.models.flow import NetworkFlow
from app.models.incident import Incident, IncidentEvidence
from app.services.incident_management import OPEN_STATUSES


def list_flows(
    db: Session, limit: int = 100, offset: int = 0, source_ip: str | None = None
) -> list[NetworkFlow]:
    query = db.query(NetworkFlow)
    if source_ip:
        query = query.filter(NetworkFlow.source_ip == source_ip)
    return query.order_by(NetworkFlow.timestamp.desc()).offset(offset).limit(limit).all()


def list_detections(
    db: Session, limit: int = 100, offset: int = 0, severity: Severity | None = None
) -> list[DetectionEvent]:
    query = db.query(DetectionEvent)
    if severity:
        query = query.filter(DetectionEvent.severity == severity)
    return query.order_by(DetectionEvent.timestamp.desc()).offset(offset).limit(limit).all()


def get_detection(db: Session, detection_id: int) -> DetectionEvent | None:
    return db.get(DetectionEvent, detection_id)


def list_incidents(
    db: Session, limit: int = 100, offset: int = 0, status: IncidentStatus | None = None
) -> list[Incident]:
    query = db.query(Incident)
    if status:
        query = query.filter(Incident.status == status)
    return query.order_by(Incident.last_seen.desc()).offset(offset).limit(limit).all()


def get_incident(db: Session, incident_id: int) -> Incident | None:
    return db.get(Incident, incident_id)


def get_incident_evidence(db: Session, incident_id: int) -> list[IncidentEvidence]:
    return (
        db.query(IncidentEvidence)
        .filter_by(incident_id=incident_id)
        .order_by(IncidentEvidence.created_at)
        .all()
    )


def build_incident_timeline(db: Session, incident: Incident) -> list[dict]:
    """Built entirely from real linked evidence/events — never fabricated
    entries. Falls back to just first-seen/created-at if no evidence rows
    exist yet."""
    entries = [{"timestamp": incident.first_seen, "description": "First activity observed"}]
    for evidence in get_incident_evidence(db, incident.id):
        event = db.get(DetectionEvent, evidence.event_id)
        if event is not None:
            entries.append(
                {
                    "timestamp": event.timestamp,
                    "description": f"{event.detection_type}: {evidence.description}",
                }
            )
    entries.append(
        {"timestamp": incident.created_at, "description": f"Incident {incident.incident_number} created"}
    )
    entries.sort(key=lambda e: e["timestamp"])
    return entries


def get_incident_detection_methods(db: Session, incident: Incident) -> list[str]:
    methods = set()
    for evidence in get_incident_evidence(db, incident.id):
        event = db.get(DetectionEvent, evidence.event_id)
        if event is not None:
            methods.add(event.detection_method.value)
    return sorted(methods)


def list_devices(db: Session, limit: int = 100, offset: int = 0) -> list[Device]:
    return db.query(Device).order_by(Device.last_seen.desc()).offset(offset).limit(limit).all()


def dashboard_summary(db: Session) -> dict:
    active_devices = db.query(Device).filter(Device.status == DeviceStatus.ONLINE).count()
    open_incidents = db.query(Incident).filter(Incident.status.in_(OPEN_STATUSES)).count()
    critical_incidents = (
        db.query(Incident)
        .filter(Incident.severity == Severity.CRITICAL, Incident.status.in_(OPEN_STATUSES))
        .count()
    )
    total_flows = db.query(NetworkFlow).count()
    recent_detections = (
        db.query(DetectionEvent).order_by(DetectionEvent.timestamp.desc()).limit(10).all()
    )
    threat_rows = db.query(Incident.attack_type, func.count(Incident.id)).group_by(
        Incident.attack_type
    ).all()

    return {
        "active_devices": active_devices,
        "open_incidents": open_incidents,
        "critical_incidents": critical_incidents,
        "total_flows": total_flows,
        "recent_detections": recent_detections,
        "threat_distribution": [
            {"attack_type": attack_type, "count": count} for attack_type, count in threat_rows
        ],
    }
