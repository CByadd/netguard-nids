from app.detection.rules.base import DetectionRule, RuleContext, RuleMatch
from app.models.enums import Severity


class PortScanRule(DetectionRule):
    rule_id = "RULE-PORT-SCAN"
    name = "Port Scan"
    description = (
        "A single source contacted many distinct destination ports with a "
        "high failure rate in a short window — the signature of port scanning."
    )
    category = "reconnaissance"
    severity = Severity.HIGH

    def __init__(
        self,
        min_unique_ports: int = 15,
        min_failed_ratio: float = 0.5,
    ):
        self.min_unique_ports = min_unique_ports
        self.min_failed_ratio = min_failed_ratio

    def evaluate(self, context: RuleContext) -> RuleMatch | None:
        f = context.features
        if f.unique_destination_ports < self.min_unique_ports:
            return None
        if f.failed_connection_ratio < self.min_failed_ratio:
            return None

        # Confidence scales with how far both indicators exceed their
        # thresholds, capped at 0.99 — never claim absolute certainty from rules alone.
        port_excess = f.unique_destination_ports / self.min_unique_ports
        failure_excess = f.failed_connection_ratio / self.min_failed_ratio
        confidence = min(0.99, 0.5 + 0.15 * (port_excess + failure_excess - 2))

        evidence = [
            f"{f.unique_destination_ports} unique destination ports contacted",
            f"{f.failed_connection_ratio:.0%} of connections failed to establish",
            f"{f.connection_frequency:.1f} connection attempts/sec",
        ]

        return RuleMatch(
            rule_id=self.rule_id,
            name=self.name,
            category=self.category,
            severity=self.severity,
            confidence=round(confidence, 2),
            evidence=evidence,
        )
