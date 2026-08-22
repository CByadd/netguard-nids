from app.detection.rules.base import DetectionRule, RuleContext, RuleMatch
from app.models.enums import Severity


class ConnectionFloodRule(DetectionRule):
    rule_id = "RULE-CONN-FLOOD"
    name = "Connection Flood"
    description = (
        "A single source opened connections far more frequently than normal "
        "for it — consistent with a denial-of-service or flooding attempt."
    )
    category = "denial_of_service"
    severity = Severity.HIGH

    def __init__(
        self,
        absolute_min_connections_per_second: float = 20.0,
        baseline_deviation_ratio: float = 3.0,
    ):
        self.absolute_min_connections_per_second = absolute_min_connections_per_second
        self.baseline_deviation_ratio = baseline_deviation_ratio

    def evaluate(self, context: RuleContext) -> RuleMatch | None:
        f = context.features
        rate = f.connection_frequency

        if rate < self.absolute_min_connections_per_second:
            return None

        evidence = [f"{rate:.1f} connections/sec from a single source"]
        deviation = None

        # Baseline comparison sharpens confidence when history is available,
        # but the rule still fires on the absolute threshold alone otherwise.
        if context.baseline_packets_per_second and context.baseline_packets_per_second > 0:
            deviation = f.packets_per_second / context.baseline_packets_per_second
            if deviation < self.baseline_deviation_ratio:
                return None
            evidence.append(
                f"packet rate is {deviation:.1f}x the established baseline"
            )

        confidence = min(0.99, 0.6 + 0.05 * (rate / self.absolute_min_connections_per_second - 1))
        if deviation is not None:
            confidence = min(0.99, confidence + 0.1)

        return RuleMatch(
            rule_id=self.rule_id,
            name=self.name,
            category=self.category,
            severity=self.severity,
            confidence=round(confidence, 2),
            evidence=evidence,
        )
