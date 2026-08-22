from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import TrafficSource


class NetworkFlowOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    timestamp: datetime
    source_ip: str
    destination_ip: str
    source_port: int
    destination_port: int
    protocol: str
    packet_count: int
    byte_count: int
    duration: float
    connection_state: str | None
    source: TrafficSource
