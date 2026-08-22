from app.detection.rules.base import DetectionRule, RuleContext, RuleMatch
from app.models.enums import Severity


class TrafficAnomalyRule(DetectionRule):
    rule_id = "RULE-TRAFFIC-ANOMALY"
    name = "Traffic Anomaly"
    description = (
        "Packet or byte rate deviates sharply from this source's established "
        "baseline, without matching a more specific rule."
    )
    category = "anomaly"
    severity = Severity.MEDIUM

    def __init__(self, deviation_ratio: float = 4.0):
        self.deviation_ratio = deviation_ratio

    def evaluate(self, context: RuleContext) -> RuleMatch | None:
        # Requires a baseline — without one there's nothing to deviate from,
        # so the rule stays silent rather than guessing at "normal".
        if not context.baseline_packets_per_second or not context.baseline_bytes_per_second:
            return None
        if context.baseline_packets_per_second <= 0 or context.baseline_bytes_per_second <= 0:
            return None

        f = context.features
        packet_deviation = f.packets_per_second / context.baseline_packets_per_second
        byte_deviation = f.bytes_per_second / context.baseline_bytes_per_second

        if packet_deviation < self.deviation_ratio and byte_deviation < self.deviation_ratio:
            return None

        max_deviation = max(packet_deviation, byte_deviation)
        confidence = min(0.9, 0.4 + 0.1 * (max_deviation / self.deviation_ratio))

        evidence = [
            f"packet rate is {packet_deviation:.1f}x baseline "
            f"({f.packets_per_second:.1f} vs {context.baseline_packets_per_second:.1f} pkt/s)",
            f"byte rate is {byte_deviation:.1f}x baseline "
            f"({f.bytes_per_second:.1f} vs {context.baseline_bytes_per_second:.1f} B/s)",
        ]

        return RuleMatch(
            rule_id=self.rule_id,
            name=self.name,
            category=self.category,
            severity=self.severity,
            confidence=round(confidence, 2),
            evidence=evidence,
        )
