from datetime import datetime

from sqlalchemy import JSON, Enum, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.enums import TrafficSource


class NetworkFlow(Base):
    __tablename__ = "network_flows"

    id: Mapped[int] = mapped_column(primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(index=True)
    source_ip: Mapped[str] = mapped_column(String(45), index=True)
    destination_ip: Mapped[str] = mapped_column(String(45), index=True)
    source_port: Mapped[int] = mapped_column(Integer)
    destination_port: Mapped[int] = mapped_column(Integer)
    protocol: Mapped[str] = mapped_column(String(10))
    packet_count: Mapped[int] = mapped_column(Integer)
    byte_count: Mapped[int] = mapped_column(Integer)
    duration: Mapped[float] = mapped_column(Float)
    tcp_flags: Mapped[str | None] = mapped_column(String(20))
    connection_state: Mapped[str | None] = mapped_column(String(20))
    source: Mapped[TrafficSource] = mapped_column(
        Enum(TrafficSource, name="traffic_source"), default=TrafficSource.LIVE
    )


class TrafficFeatures(Base):
    __tablename__ = "traffic_features"

    id: Mapped[int] = mapped_column(primary_key=True)
    flow_id: Mapped[int] = mapped_column(ForeignKey("network_flows.id"), index=True)
    packets_per_second: Mapped[float] = mapped_column(Float)
    bytes_per_second: Mapped[float] = mapped_column(Float)
    unique_destination_ports: Mapped[int] = mapped_column(Integer)
    unique_destination_addresses: Mapped[int] = mapped_column(Integer)
    failed_connection_ratio: Mapped[float] = mapped_column(Float)
    connection_frequency: Mapped[float] = mapped_column(Float)
    flow_duration: Mapped[float] = mapped_column(Float)
    protocol_distribution: Mapped[dict | None] = mapped_column(JSON)
