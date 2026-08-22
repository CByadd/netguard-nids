from datetime import datetime

from sqlalchemy import JSON, Enum, Float, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.enums import DetectionMethod, DetectionStatus, Severity


class DetectionEvent(Base):
    __tablename__ = "detection_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(index=True)
    source_ip: Mapped[str] = mapped_column(String(45), index=True)
    destination_ip: Mapped[str] = mapped_column(String(45), index=True)
    detection_type: Mapped[str] = mapped_column(String(50))
    detection_method: Mapped[DetectionMethod] = mapped_column(
        Enum(DetectionMethod, name="detection_method")
    )
    confidence: Mapped[float] = mapped_column(Float)
    severity: Mapped[Severity] = mapped_column(Enum(Severity, name="severity"))
    anomaly_score: Mapped[float | None] = mapped_column(Float)
    status: Mapped[DetectionStatus] = mapped_column(
        Enum(DetectionStatus, name="detection_status"), default=DetectionStatus.NEW
    )
    # List of human-readable evidence strings backing this detection — never a bare "attack=true".
    evidence: Mapped[list | None] = mapped_column(JSON)
