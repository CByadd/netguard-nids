from app.detection.engine import RuleEngine
from app.detection.rules.base import RuleContext
from app.detection.rules.connection_flood import ConnectionFloodRule
from app.detection.rules.port_scan import PortScanRule
from app.detection.rules.repeated_auth_failure import RepeatedAuthFailureRule
from app.detection.rules.traffic_anomaly import TrafficAnomalyRule
from app.services.feature_extraction import TrafficFeatureSet


def features(**overrides) -> TrafficFeatureSet:
    base = dict(
        packets_per_second=1.0,
        bytes_per_second=100.0,
        unique_destination_ports=1,
        unique_destination_addresses=1,
        failed_connection_ratio=0.0,
        connection_frequency=1.0,
        flow_duration=0.1,
        protocol_distribution={"TCP": 1.0},
    )
    base.update(overrides)
    return TrafficFeatureSet(**base)


def test_port_scan_rule_fires_on_many_ports_and_failures():
    rule = PortScanRule(min_unique_ports=15, min_failed_ratio=0.5)
    ctx = RuleContext(features=features(unique_destination_ports=30, failed_connection_ratio=0.9))

    match = rule.evaluate(ctx)

    assert match is not None
    assert match.rule_id == "RULE-PORT-SCAN"
    assert 0.0 < match.confidence <= 0.99
    assert any("unique destination ports" in e for e in match.evidence)


def test_port_scan_rule_silent_on_normal_traffic():
    rule = PortScanRule()
    ctx = RuleContext(features=features(unique_destination_ports=2, failed_connection_ratio=0.0))
    assert rule.evaluate(ctx) is None


def test_connection_flood_requires_absolute_threshold():
    rule = ConnectionFloodRule(absolute_min_connections_per_second=20.0)
    below = RuleContext(features=features(connection_frequency=10.0))
    above = RuleContext(features=features(connection_frequency=50.0))

    assert rule.evaluate(below) is None
    assert rule.evaluate(above) is not None


def test_connection_flood_uses_baseline_when_available():
    rule = ConnectionFloodRule(
        absolute_min_connections_per_second=20.0, baseline_deviation_ratio=3.0
    )
    ctx = RuleContext(
        features=features(connection_frequency=50.0, packets_per_second=10.0),
        baseline_packets_per_second=1.0,
    )
    match = rule.evaluate(ctx)
    assert match is not None
    assert any("baseline" in e for e in match.evidence)


def test_repeated_auth_failure_distinguishes_from_port_scan():
    rule = RepeatedAuthFailureRule()
    single_target = RuleContext(
        features=features(
            unique_destination_ports=1, failed_connection_ratio=0.8, connection_frequency=5.0
        )
    )
    many_targets = RuleContext(
        features=features(
            unique_destination_ports=30, failed_connection_ratio=0.8, connection_frequency=5.0
        )
    )

    assert rule.evaluate(single_target) is not None
    assert rule.evaluate(many_targets) is None


def test_traffic_anomaly_silent_without_baseline():
    rule = TrafficAnomalyRule()
    ctx = RuleContext(features=features(packets_per_second=1000.0))
    assert rule.evaluate(ctx) is None


def test_traffic_anomaly_fires_on_baseline_deviation():
    rule = TrafficAnomalyRule(deviation_ratio=4.0)
    ctx = RuleContext(
        features=features(packets_per_second=100.0, bytes_per_second=10000.0),
        baseline_packets_per_second=10.0,
        baseline_bytes_per_second=1000.0,
    )
    match = rule.evaluate(ctx)
    assert match is not None


def test_rule_engine_collects_all_matches():
    engine = RuleEngine()
    ctx = RuleContext(features=features(unique_destination_ports=30, failed_connection_ratio=0.9))
    matches = engine.evaluate(ctx)
    assert any(m.rule_id == "RULE-PORT-SCAN" for m in matches)


def test_rule_engine_returns_empty_for_benign_traffic():
    engine = RuleEngine()
    ctx = RuleContext(features=features())
    assert engine.evaluate(ctx) == []
