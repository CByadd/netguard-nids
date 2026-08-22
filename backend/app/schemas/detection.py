from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import DetectionMethod, DetectionStatus, Severity


class DetectionEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    timestamp: datetime
    source_ip: str
    destination_ip: str
    detection_type: str
    detection_method: DetectionMethod
    confidence: float
    severity: Severity
    anomaly_score: float | None
    status: DetectionStatus
    evidence: list[str] | None
