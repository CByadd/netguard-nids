from dataclasses import dataclass, field

from app.detection.rules.base import RuleMatch
from app.ml.inference import MLPrediction
from app.models.enums import Severity

# Maps a rule's category to the ML classifier's matching class label, so we
# can tell when ML independently corroborates a rule rather than just
# happening to fire on the same traffic.
_CATEGORY_TO_ML_CLASS = {
    "reconnaissance": "port_scan",
    "denial_of_service": "dos",
    "brute_force": "brute_force",
}

_CATEGORY_TITLES = {
    "reconnaissance": "Potential Port Scanning Activity",
    "denial_of_service": "Potential Connection Flood / Denial-of-Service Activity",
    "brute_force": "Potential Brute-Force Authentication Activity",
    "anomaly": "Traffic Anomaly Detected",
}

_SEVERITY_ORDER = [Severity.LOW, Severity.MEDIUM, Severity.HIGH, Severity.CRITICAL]


@dataclass
class DeductionInput:
    rule_matches: list[RuleMatch] = field(default_factory=list)
    ml_classification: MLPrediction | None = None
    ml_anomaly: MLPrediction | None = None
    # A proxy for "historical events" / "related source activity" (spec
    # section 12) — the caller (correlation service, Phase 9) supplies this
    # from a DB query; the deduction engine itself stays DB-free and testable.
    recent_related_detection_count: int = 0


@dataclass
class Deduction:
    title: str
    attack_type: str
    confidence: float
    severity: Severity
    reasons: list[str]
    rule_ids: list[str]
    ml_corroborated: bool


def deduce(deduction_input: DeductionInput) -> Deduction | None:
    """Combine rule evidence, ML predictions, and recent related-activity
    history into one labeled, explained conclusion.

    Deterministic and reproducible — same input always yields the same
    output. No LLM involved in producing the label, confidence, or reasons
    (spec section 12); this is plain, auditable arithmetic over evidence.
    """
    if deduction_input.rule_matches:
        return _deduce_from_rules(deduction_input)
    return _deduce_from_ml_only(deduction_input)


def _primary_match(matches: list[RuleMatch]) -> RuleMatch:
    return max(matches, key=lambda m: (_SEVERITY_ORDER.index(m.severity), m.confidence))


def _deduce_from_rules(deduction_input: DeductionInput) -> Deduction:
    primary = _primary_match(deduction_input.rule_matches)
    reasons: list[str] = []
    for match in deduction_input.rule_matches:
        reasons.extend(match.evidence)

    confidence = max(m.confidence for m in deduction_input.rule_matches)
    ml_corroborated = False

    ml_classification = deduction_input.ml_classification
    if ml_classification is not None:
        expected_class = _CATEGORY_TO_ML_CLASS.get(primary.category)
        if expected_class and ml_classification.prediction == expected_class:
            ml_corroborated = True
            confidence = min(0.99, confidence + 0.05)
            reasons.append(
                f"ML classifier independently agrees "
                f"({ml_classification.prediction}, {ml_classification.confidence:.0%} confidence)"
            )

    ml_anomaly = deduction_input.ml_anomaly
    if primary.category == "anomaly" and ml_anomaly and ml_anomaly.prediction == "anomaly":
        ml_corroborated = True
        confidence = min(0.99, confidence + 0.05)
        reasons.append("ML anomaly detector independently flags this traffic")

    if deduction_input.recent_related_detection_count > 0:
        confidence = min(
            0.99, confidence + min(0.1, 0.02 * deduction_input.recent_related_detection_count)
        )
        reasons.append(
            f"{deduction_input.recent_related_detection_count} related detection(s) "
            f"from this source in the recent window"
        )

    return Deduction(
        title=_CATEGORY_TITLES.get(primary.category, primary.name),
        attack_type=primary.category,
        confidence=round(confidence, 2),
        severity=primary.severity,
        reasons=reasons,
        rule_ids=[m.rule_id for m in deduction_input.rule_matches],
        ml_corroborated=ml_corroborated,
    )


def _deduce_from_ml_only(deduction_input: DeductionInput) -> Deduction | None:
    """No rule fired. Per spec section 6, an ML prediction alone is never a
    confirmed detection — capped at LOW/MEDIUM severity, lower confidence,
    and always labeled unconfirmed."""
    reasons: list[str] = []
    confidence = 0.0
    is_suspicious = False
    attack_type = "anomaly"

    ml_classification = deduction_input.ml_classification
    if ml_classification is not None and ml_classification.prediction != "normal":
        is_suspicious = True
        attack_type = ml_classification.prediction
        confidence = max(confidence, ml_classification.confidence * 0.6)
        reasons.append(
            f"ML classifier flagged this as '{ml_classification.prediction}' "
            f"({ml_classification.confidence:.0%} confidence) — no rule corroborates this"
        )

    ml_anomaly = deduction_input.ml_anomaly
    if ml_anomaly is not None and ml_anomaly.prediction == "anomaly":
        is_suspicious = True
        confidence = max(confidence, ml_anomaly.confidence * 0.5)
        reasons.append("ML anomaly detector flagged this traffic — no rule corroborates this")

    if not is_suspicious:
        return None

    if deduction_input.recent_related_detection_count > 0:
        confidence = min(
            0.9, confidence + min(0.1, 0.02 * deduction_input.recent_related_detection_count)
        )
        reasons.append(
            f"{deduction_input.recent_related_detection_count} related detection(s) "
            f"from this source in the recent window"
        )

    severity = Severity.MEDIUM if confidence >= 0.5 else Severity.LOW

    return Deduction(
        title="Suspicious Traffic (ML-flagged, unconfirmed by rules)",
        attack_type=attack_type,
        confidence=round(confidence, 2),
        severity=severity,
        reasons=reasons,
        rule_ids=[],
        ml_corroborated=False,
    )
