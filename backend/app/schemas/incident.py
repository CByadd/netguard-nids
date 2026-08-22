from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import IncidentStatus, Severity


class IncidentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    incident_number: str
    title: str
    attack_type: str
    source: str
    target: str
    severity: Severity
    confidence: float
    risk_score: float
    status: IncidentStatus
    first_seen: datetime
    last_seen: datetime


class EvidenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    evidence_type: str
    description: str
    weight: float
    created_at: datetime


class TimelineEntry(BaseModel):
    timestamp: datetime
    description: str


class IncidentDetailOut(IncidentOut):
    created_at: datetime
    updated_at: datetime
    evidence: list[EvidenceOut]
    timeline: list[TimelineEntry]
    detection_methods: list[str]


class IncidentStatusUpdate(BaseModel):
    status: IncidentStatus
