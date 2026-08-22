from app.detection.rules.base import DetectionRule, RuleContext, RuleMatch
from app.models.enums import Severity


class RepeatedAuthFailureRule(DetectionRule):
    rule_id = "RULE-REPEATED-AUTH-FAILURE"
    name = "Repeated Authentication Failures"
    description = (
        "A single source repeatedly failed to connect to the same one or two "
        "services — consistent with brute-force credential guessing."
    )
    category = "brute_force"
    severity = Severity.MEDIUM

    def __init__(
        self,
        max_unique_ports: int = 2,
        min_failed_ratio: float = 0.6,
        min_attempts_per_second: float = 1.0,
    ):
        self.max_unique_ports = max_unique_ports
        self.min_failed_ratio = min_failed_ratio
        self.min_attempts_per_second = min_attempts_per_second

    def evaluate(self, context: RuleContext) -> RuleMatch | None:
        f = context.features

        # Distinguishes this from a port scan: few targets, not many.
        if f.unique_destination_ports > self.max_unique_ports:
            return None
        if f.failed_connection_ratio < self.min_failed_ratio:
            return None
        if f.connection_frequency < self.min_attempts_per_second:
            return None

        confidence = min(0.95, 0.5 + 0.4 * f.failed_connection_ratio)

        evidence = [
            f"{f.failed_connection_ratio:.0%} of attempts failed against "
            f"{f.unique_destination_ports} target port(s)",
            f"{f.connection_frequency:.1f} attempts/sec sustained",
        ]

        return RuleMatch(
            rule_id=self.rule_id,
            name=self.name,
            category=self.category,
            severity=self.severity,
            confidence=round(confidence, 2),
            evidence=evidence,
        )
