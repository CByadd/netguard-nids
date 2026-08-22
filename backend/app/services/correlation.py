from dataclasses import dataclass
from datetime import datetime


@dataclass
class CorrelationConfig:
    """Thresholds are configurable per spec section 13 — these defaults are
    a starting point, not a claim about the "correct" window."""

    time_window_seconds: float = 300.0
    require_same_source: bool = True
    require_same_destination: bool = False


@dataclass
class CorrelatedEvent:
    """The minimal shape correlation needs from a detection event — decoupled
    from the ORM model so this stays DB-free and unit-testable."""

    id: int
    timestamp: datetime
    source_ip: str
    destination_ip: str
    attack_type: str


def events_correlate(a: CorrelatedEvent, b: CorrelatedEvent, config: CorrelationConfig) -> bool:
    """Two events correlate when they share a source (and optionally a
    destination) and fall within the same time window. Behavioral
    similarity — matching attack_type — is deliberately not required here:
    a port scan followed by a brute-force attempt from the same source is
    exactly the multi-stage activity correlation is meant to surface as one
    incident, not two.
    """
    if config.require_same_source and a.source_ip != b.source_ip:
        return False
    if config.require_same_destination and a.destination_ip != b.destination_ip:
        return False
    return abs((a.timestamp - b.timestamp).total_seconds()) <= config.time_window_seconds


def find_correlated_group(
    new_event: CorrelatedEvent,
    candidate_events: list[CorrelatedEvent],
    config: CorrelationConfig | None = None,
) -> list[CorrelatedEvent]:
    """Every candidate that correlates with `new_event`, plus the event
    itself. The caller (incident management, Phase 11) uses this to decide
    whether to attach to an existing incident or open a new one.

    # ponytail: compares every candidate against the new event only (a star,
    # not full transitive clustering) — correct for "does this new event
    # join the group anchored on it", not for merging two pre-existing
    # groups. Upgrade to graph-based clustering if that merge case shows up.
    """
    config = config or CorrelationConfig()
    group = [e for e in candidate_events if events_correlate(new_event, e, config)]
    group.append(new_event)
    return group
