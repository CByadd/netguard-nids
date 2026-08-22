from dataclasses import dataclass

import pytest

from app.services.feature_extraction import extract_features


@dataclass
class Flow:
    destination_ip: str
    destination_port: int
    protocol: str
    packet_count: int
    byte_count: int
    duration: float
    connection_state: str | None = None


def test_empty_flows_returns_zeroed_features():
    features = extract_features([], window_seconds=10)
    assert features.packets_per_second == 0.0
    assert features.unique_destination_ports == 0
    assert features.protocol_distribution == {}


def test_rejects_non_positive_window():
    with pytest.raises(ValueError):
        extract_features([Flow("10.0.0.1", 80, "TCP", 1, 100, 0.1)], window_seconds=0)


def test_port_scan_shaped_traffic_has_high_unique_ports_and_failures():
    flows = [
        Flow("10.0.0.1", port, "TCP", 1, 60, 0.01, connection_state="S0")
        for port in range(1, 21)
    ]
    features = extract_features(flows, window_seconds=2.0)

    assert features.unique_destination_ports == 20
    assert features.unique_destination_addresses == 1
    assert features.failed_connection_ratio == 1.0
    assert features.connection_frequency == 10.0  # 20 flows / 2s
    assert features.packets_per_second == 10.0  # 20 packets / 2s


def test_protocol_distribution_sums_to_one():
    flows = [
        Flow("10.0.0.1", 80, "TCP", 1, 100, 0.1),
        Flow("10.0.0.2", 53, "UDP", 1, 100, 0.1),
        Flow("10.0.0.3", 53, "UDP", 1, 100, 0.1),
    ]
    features = extract_features(flows, window_seconds=1.0)

    assert features.protocol_distribution == pytest.approx({"TCP": 1 / 3, "UDP": 2 / 3})
    assert sum(features.protocol_distribution.values()) == pytest.approx(1.0)


def test_failed_connection_ratio_ignores_normal_states():
    flows = [
        Flow("10.0.0.1", 80, "TCP", 1, 100, 0.1, connection_state="ESTABLISHED"),
        Flow("10.0.0.1", 81, "TCP", 1, 100, 0.1, connection_state="S0"),
    ]
    features = extract_features(flows, window_seconds=1.0)

    assert features.failed_connection_ratio == 0.5
