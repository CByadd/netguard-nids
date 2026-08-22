from datetime import datetime, timezone

import pytest
from scapy.all import IP, TCP, UDP

from collector.collectors import live_collector
from collector.collectors.live_collector import (
    CollectorUnavailable,
    FlowAccumulator,
    _accumulate,
    _flow_key,
    capture_flows,
    group_by_source,
)


def test_flow_key_for_tcp_packet():
    pkt = IP(src="10.0.0.1", dst="10.0.0.2") / TCP(sport=51000, dport=443, flags="S")
    assert _flow_key(pkt) == ("10.0.0.1", "10.0.0.2", 51000, 443, "TCP")


def test_flow_key_for_udp_packet():
    pkt = IP(src="10.0.0.1", dst="10.0.0.2") / UDP(sport=51000, dport=53)
    assert _flow_key(pkt) == ("10.0.0.1", "10.0.0.2", 51000, 53, "UDP")


def test_flow_key_none_for_non_ip_packet():
    from scapy.all import Ether

    assert _flow_key(Ether()) is None


def test_accumulate_tracks_packet_and_byte_counts():
    from collections import defaultdict

    flows = defaultdict(FlowAccumulator)
    pkt = IP(src="10.0.0.1", dst="10.0.0.2") / TCP(sport=51000, dport=443, flags="S")

    _accumulate(pkt, flows)
    _accumulate(pkt, flows)

    key = ("10.0.0.1", "10.0.0.2", 51000, 443, "TCP")
    assert flows[key].packet_count == 2
    assert flows[key].byte_count == 2 * len(pkt)


@pytest.mark.parametrize(
    "flags,expected",
    [
        (set(), None),
        ({"S"}, "S0"),
        ({"S", "A"}, "ESTABLISHED"),
        ({"R"}, "RSTO"),
        ({"S", "R"}, "RSTO"),
    ],
)
def test_connection_state_inference(flags, expected):
    acc = FlowAccumulator(flags_seen=flags)
    assert acc.connection_state() == expected


def test_duration_uses_first_and_last_seen():
    acc = FlowAccumulator(
        first_seen=datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
        last_seen=datetime(2026, 1, 1, 12, 0, 5, tzinfo=timezone.utc),
    )
    assert acc.duration() == 5.0


def test_duration_is_zero_when_never_seen():
    assert FlowAccumulator().duration() == 0.0


def test_capture_flows_fails_safely_without_scapy(monkeypatch):
    monkeypatch.setattr(live_collector, "SCAPY_AVAILABLE", False)
    with pytest.raises(CollectorUnavailable, match="scapy is not installed"):
        capture_flows("eth0", 1.0)


def test_capture_flows_fails_safely_on_permission_error(monkeypatch):
    def raise_permission_error(**kwargs):
        raise PermissionError("Operation not permitted")

    monkeypatch.setattr(live_collector, "sniff", raise_permission_error)
    with pytest.raises(CollectorUnavailable, match="permissions"):
        capture_flows("eth0", 1.0)


def test_capture_flows_fails_safely_on_bad_interface(monkeypatch):
    def raise_os_error(**kwargs):
        raise OSError("No such device")

    monkeypatch.setattr(live_collector, "sniff", raise_os_error)
    with pytest.raises(CollectorUnavailable, match="Could not open interface"):
        capture_flows("not-a-real-interface", 1.0)


def test_group_by_source_groups_multiple_flows_from_same_source():
    flows = {
        ("10.0.0.1", "10.0.0.2", 51000, 443, "TCP"): FlowAccumulator(packet_count=3, byte_count=300),
        ("10.0.0.1", "10.0.0.3", 51001, 80, "TCP"): FlowAccumulator(packet_count=2, byte_count=200),
        ("10.0.0.9", "10.0.0.2", 51002, 443, "TCP"): FlowAccumulator(packet_count=1, byte_count=100),
    }

    grouped = group_by_source(flows)

    assert len(grouped["10.0.0.1"]) == 2
    assert len(grouped["10.0.0.9"]) == 1
    assert grouped["10.0.0.1"][0].destination_ip in ("10.0.0.2", "10.0.0.3")
