import math
from datetime import datetime

from pydantic import BaseModel, field_validator


class NormalizedFlow(BaseModel):
    """The common flow shape every dataset adapter (and, later, the live
    collector) must produce. This is what feature extraction and detection
    consume, so training/serving never see two different schemas."""

    timestamp: datetime
    source_ip: str
    destination_ip: str
    source_port: int
    destination_port: int
    protocol: str
    packet_count: int
    byte_count: int
    duration: float
    tcp_flags: str | None = None
    connection_state: str | None = None
    label: str | None = None  # ground-truth label from the dataset, if present

    @field_validator("packet_count", "byte_count")
    @classmethod
    def _non_negative_count(cls, v: int) -> int:
        if v < 0:
            raise ValueError("counts cannot be negative")
        return v

    @field_validator("duration")
    @classmethod
    def _finite_duration(cls, v: float) -> float:
        if math.isnan(v) or math.isinf(v) or v < 0:
            raise ValueError("duration must be a finite, non-negative number")
        return v

    @field_validator("source_port", "destination_port")
    @classmethod
    def _valid_port(cls, v: int) -> int:
        if not (0 <= v <= 65535):
            raise ValueError("port out of range")
        return v
