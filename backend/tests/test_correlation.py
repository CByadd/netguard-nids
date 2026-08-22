from datetime import datetime, timedelta

from app.services.correlation import (
    CorrelatedEvent,
    CorrelationConfig,
    events_correlate,
    find_correlated_group,
)

T0 = datetime(2026, 1, 1, 12, 0, 0)


def event(id, source_ip="10.0.0.1", destination_ip="10.0.0.2", offset_seconds=0, attack_type="port_scan"):
    return CorrelatedEvent(
        id=id,
        timestamp=T0 + timedelta(seconds=offset_seconds),
        source_ip=source_ip,
        destination_ip=destination_ip,
        attack_type=attack_type,
    )


def test_same_source_within_window_correlates():
    a = event(1, offset_seconds=0)
    b = event(2, offset_seconds=100)
    assert events_correlate(a, b, CorrelationConfig(time_window_seconds=300)) is True


def test_same_source_outside_window_does_not_correlate():
    a = event(1, offset_seconds=0)
    b = event(2, offset_seconds=1000)
    assert events_correlate(a, b, CorrelationConfig(time_window_seconds=300)) is False


def test_different_source_does_not_correlate_by_default():
    a = event(1, source_ip="10.0.0.1")
    b = event(2, source_ip="10.0.0.9")
    assert events_correlate(a, b, CorrelationConfig()) is False


def test_different_attack_type_still_correlates():
    """A port scan followed by a brute-force attempt from the same source
    is multi-stage activity — one incident, not two isolated ones."""
    a = event(1, attack_type="port_scan", offset_seconds=0)
    b = event(2, attack_type="brute_force", offset_seconds=60)
    assert events_correlate(a, b, CorrelationConfig()) is True


def test_find_correlated_group_includes_only_matching_candidates():
    anchor = event(1, offset_seconds=200)
    candidates = [
        event(2, offset_seconds=0),  # within window, same source -> matches
        event(3, offset_seconds=900),  # outside window -> excluded
        event(4, source_ip="10.0.0.9", offset_seconds=200),  # different source -> excluded
    ]

    group = find_correlated_group(anchor, candidates, CorrelationConfig(time_window_seconds=300))

    ids = {e.id for e in group}
    assert ids == {1, 2}


def test_require_same_destination_narrows_correlation():
    config = CorrelationConfig(require_same_destination=True)
    anchor = event(1, destination_ip="10.0.0.2")
    same_target = event(2, destination_ip="10.0.0.2")
    other_target = event(3, destination_ip="10.0.0.3")

    group = find_correlated_group(anchor, [same_target, other_target], config)

    ids = {e.id for e in group}
    assert ids == {1, 2}
