from pydantic import BaseModel

from app.schemas.detection import DetectionEventOut


class ThreatDistributionEntry(BaseModel):
    attack_type: str
    count: int


class DashboardSummary(BaseModel):
    active_devices: int
    open_incidents: int
    critical_incidents: int
    total_flows: int
    recent_detections: list[DetectionEventOut]
    threat_distribution: list[ThreatDistributionEntry]
