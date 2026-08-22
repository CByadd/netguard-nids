from app.detection.rules.base import DetectionRule, RuleContext, RuleMatch
from app.detection.rules.connection_flood import ConnectionFloodRule
from app.detection.rules.port_scan import PortScanRule
from app.detection.rules.repeated_auth_failure import RepeatedAuthFailureRule
from app.detection.rules.traffic_anomaly import TrafficAnomalyRule

DEFAULT_RULES: list[DetectionRule] = [
    PortScanRule(),
    ConnectionFloodRule(),
    RepeatedAuthFailureRule(),
    TrafficAnomalyRule(),
]


class RuleEngine:
    """Runs every registered rule against one context and returns every
    match. A single traffic pattern can legitimately trip more than one
    rule (e.g. connection flood + traffic anomaly) — correlation, not the
    engine, is responsible for deciding whether that's one incident or two.
    """

    def __init__(self, rules: list[DetectionRule] | None = None):
        self.rules = rules if rules is not None else DEFAULT_RULES

    def evaluate(self, context: RuleContext) -> list[RuleMatch]:
        matches = []
        for rule in self.rules:
            match = rule.evaluate(context)
            if match is not None:
                matches.append(match)
        return matches
