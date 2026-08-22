from dataclasses import dataclass

from app.models.enums import Severity

# Starting point for each severity band's contribution — not a claim about
# the "correct" values, just a documented, adjustable baseline.
_SEVERITY_BASE = {
    Severity.LOW: 20.0,
    Severity.MEDIUM: 40.0,
    Severity.HIGH: 65.0,
    Severity.CRITICAL: 85.0,
}


@dataclass
class RiskFactors:
    severity_base: float
    confidence_adjustment: float
    frequency_adjustment: float
    affected_assets_adjustment: float
    anomaly_score_adjustment: float
    correlated_events_adjustment: float


@dataclass
class RiskScore:
    score: float
    band: str
    factors: RiskFactors


def band_for(score: float) -> str:
    if score <= 25:
        return "low"
    if score <= 50:
        return "medium"
    if score <= 75:
        return "high"
    return "critical"


def calculate_risk(
    severity: Severity,
    confidence: float,
    detection_count: int,
    affected_asset_count: int,
    anomaly_score: float | None,
    correlated_event_count: int,
) -> RiskScore:
    """Every factor here is stored alongside the final score (RiskFactors)
    so the UI can show why a score is what it is (spec section 14) — this
    is arithmetic, not a learned model."""
    severity_base = _SEVERITY_BASE[severity]

    # Confidence scales the base up/down around its midpoint (0.5), +/-10 max.
    confidence_adjustment = (confidence - 0.5) * 20

    # More corroborating detections behind the same finding -> more risk, capped.
    frequency_adjustment = min(10.0, detection_count * 1.0)

    # More distinct assets touched -> broader blast radius, capped.
    affected_assets_adjustment = min(10.0, max(0, affected_asset_count - 1) * 2.0)

    anomaly_score_adjustment = 0.0
    if anomaly_score is not None:
        anomaly_score_adjustment = min(10.0, max(0.0, anomaly_score) * 20)

    # More correlated events in the same incident -> more risk, capped.
    correlated_events_adjustment = min(15.0, correlated_event_count * 3.0)

    raw_score = (
        severity_base
        + confidence_adjustment
        + frequency_adjustment
        + affected_assets_adjustment
        + anomaly_score_adjustment
        + correlated_events_adjustment
    )
    score = max(0.0, min(100.0, raw_score))

    factors = RiskFactors(
        severity_base=severity_base,
        confidence_adjustment=round(confidence_adjustment, 2),
        frequency_adjustment=round(frequency_adjustment, 2),
        affected_assets_adjustment=round(affected_assets_adjustment, 2),
        anomaly_score_adjustment=round(anomaly_score_adjustment, 2),
        correlated_events_adjustment=round(correlated_events_adjustment, 2),
    )
    return RiskScore(score=round(score, 1), band=band_for(score), factors=factors)
