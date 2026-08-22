from collections import Counter
from dataclasses import dataclass
from typing import Protocol


class FlowLike(Protocol):
    destination_ip: str
    source_port: int
    destination_port: int
    protocol: str
    packet_count: int
    byte_count: int
    duration: float
    connection_state: str | None


# Zeek/CICFlowMeter-style connection states that indicate a handshake never
# completed or was actively rejected — used for the failed-connection ratio
# that the port-scan and brute-force rules key off.
FAILED_CONNECTION_STATES = {"S0", "REJ", "RSTO", "RSTR", "RSTOS0", "RSTRH"}


@dataclass
class TrafficFeatureSet:
    packets_per_second: float
    bytes_per_second: float
    unique_destination_ports: int
    unique_destination_addresses: int
    failed_connection_ratio: float
    connection_frequency: float
    flow_duration: float
    protocol_distribution: dict[str, float]


def extract_features(flows: list[FlowLike], window_seconds: float) -> TrafficFeatureSet:
    """Aggregate flows from a single source IP observed within a window of
    `window_seconds` into the feature set rule and ML detection both consume.

    This is the one feature-computation path shared by dataset ingestion,
    ML training/evaluation, and live detection — used identically everywhere
    to avoid train/serve skew (spec section 8).
    """
    if not flows:
        return TrafficFeatureSet(0.0, 0.0, 0, 0, 0.0, 0.0, 0.0, {})
    if window_seconds <= 0:
        raise ValueError("window_seconds must be positive")

    total = len(flows)
    total_packets = sum(f.packet_count for f in flows)
    total_bytes = sum(f.byte_count for f in flows)
    total_duration = sum(f.duration for f in flows)
    failed = sum(1 for f in flows if f.connection_state in FAILED_CONNECTION_STATES)

    protocol_counts = Counter(f.protocol for f in flows)
    protocol_distribution = {p: c / total for p, c in protocol_counts.items()}

    return TrafficFeatureSet(
        packets_per_second=total_packets / window_seconds,
        bytes_per_second=total_bytes / window_seconds,
        unique_destination_ports=len({f.destination_port for f in flows}),
        unique_destination_addresses=len({f.destination_ip for f in flows}),
        failed_connection_ratio=failed / total,
        connection_frequency=total / window_seconds,
        flow_duration=total_duration / total,
        protocol_distribution=protocol_distribution,
    )
