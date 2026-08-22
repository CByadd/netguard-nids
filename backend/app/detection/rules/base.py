from dataclasses import dataclass

from app.models.enums import Severity
from app.services.feature_extraction import TrafficFeatureSet


@dataclass
class RuleContext:
    """Everything a rule can look at. Baselines are optional — a rule that
    needs one and doesn't get it must not fire, rather than guessing."""

    features: TrafficFeatureSet
    baseline_packets_per_second: float | None = None
    baseline_bytes_per_second: float | None = None


@dataclass
class RuleMatch:
    rule_id: str
    name: str
    category: str
    severity: Severity
    confidence: float
    evidence: list[str]


class DetectionRule:
    rule_id: str
    name: str
    description: str
    category: str
    severity: Severity

    def evaluate(self, context: RuleContext) -> RuleMatch | None:
        """Return a RuleMatch with evidence when the rule's conditions are
        met, else None. Never return a bare boolean — every match must carry
        the evidence that justified it."""
        raise NotImplementedError
