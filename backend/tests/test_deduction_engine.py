from app.deduction.engine import DeductionInput, deduce
from app.detection.rules.base import RuleMatch
from app.ml.inference import MLPrediction
from app.models.enums import Severity


def port_scan_match(confidence=0.8) -> RuleMatch:
    return RuleMatch(
        rule_id="RULE-PORT-SCAN",
        name="Port Scan",
        category="reconnaissance",
        severity=Severity.HIGH,
        confidence=confidence,
        evidence=["43 unique destination ports contacted", "90% of connections failed"],
    )


def test_no_signal_produces_no_deduction():
    assert deduce(DeductionInput()) is None


def test_rule_only_deduction_carries_evidence_and_severity():
    result = deduce(DeductionInput(rule_matches=[port_scan_match()]))

    assert result is not None
    assert result.title == "Potential Port Scanning Activity"
    assert result.attack_type == "reconnaissance"
    assert result.severity == Severity.HIGH
    assert "43 unique destination ports contacted" in result.reasons
    assert result.ml_corroborated is False


def test_ml_corroboration_raises_confidence_and_is_explained():
    base = deduce(DeductionInput(rule_matches=[port_scan_match()]))
    corroborated = deduce(
        DeductionInput(
            rule_matches=[port_scan_match()],
            ml_classification=MLPrediction("random_forest", "1.0.0", "port_scan", 0.95, None),
        )
    )

    assert corroborated.confidence > base.confidence
    assert corroborated.ml_corroborated is True
    assert any("ML classifier independently agrees" in r for r in corroborated.reasons)


def test_ml_disagreement_does_not_corroborate():
    result = deduce(
        DeductionInput(
            rule_matches=[port_scan_match()],
            ml_classification=MLPrediction("random_forest", "1.0.0", "dos", 0.9, None),
        )
    )
    assert result.ml_corroborated is False


def test_historical_activity_raises_confidence_and_is_capped():
    few = deduce(
        DeductionInput(rule_matches=[port_scan_match()], recent_related_detection_count=2)
    )
    many = deduce(
        DeductionInput(rule_matches=[port_scan_match()], recent_related_detection_count=50)
    )

    assert few.confidence > port_scan_match().confidence
    assert many.confidence <= 0.99


def test_ml_only_signal_is_capped_below_high_severity():
    result = deduce(
        DeductionInput(
            ml_classification=MLPrediction("random_forest", "1.0.0", "dos", 0.99, None),
        )
    )

    assert result is not None
    assert result.severity in (Severity.LOW, Severity.MEDIUM)
    assert "unconfirmed" in result.title.lower()
    assert result.rule_ids == []


def test_ml_only_anomaly_signal():
    result = deduce(
        DeductionInput(
            ml_anomaly=MLPrediction("isolation_forest", "1.0.0", "anomaly", 0.8, 0.4),
        )
    )
    assert result is not None
    assert result.attack_type == "anomaly"


def test_ml_normal_prediction_alone_produces_no_deduction():
    result = deduce(
        DeductionInput(
            ml_classification=MLPrediction("random_forest", "1.0.0", "normal", 0.99, None),
            ml_anomaly=MLPrediction("isolation_forest", "1.0.0", "normal", 0.1, -0.1),
        )
    )
    assert result is None
