import pytest

from app.models.enums import Severity
from app.risk.scoring import band_for, calculate_risk


@pytest.mark.parametrize(
    "score,expected",
    [(0, "low"), (25, "low"), (26, "medium"), (50, "medium"), (51, "high"), (75, "high"), (76, "critical"), (100, "critical")],
)
def test_band_boundaries(score, expected):
    assert band_for(score) == expected


def test_higher_confidence_increases_score():
    low_conf = calculate_risk(Severity.HIGH, 0.5, 1, 1, None, 0)
    high_conf = calculate_risk(Severity.HIGH, 0.99, 1, 1, None, 0)
    assert high_conf.score > low_conf.score


def test_score_never_exceeds_100_or_drops_below_0():
    maxed = calculate_risk(Severity.CRITICAL, 0.99, 100, 100, 10.0, 100)
    minimal = calculate_risk(Severity.LOW, 0.0, 0, 1, None, 0)
    assert maxed.score <= 100.0
    assert minimal.score >= 0.0


def test_factors_are_individually_reported():
    result = calculate_risk(Severity.MEDIUM, 0.8, 3, 2, 0.5, 2)
    assert result.factors.severity_base == 40.0
    assert result.factors.confidence_adjustment > 0
    assert result.factors.correlated_events_adjustment == 6.0


def test_correlated_events_increase_score_and_are_capped():
    few = calculate_risk(Severity.MEDIUM, 0.7, 1, 1, None, 1)
    many = calculate_risk(Severity.MEDIUM, 0.7, 1, 1, None, 50)
    assert many.score > few.score
    assert many.factors.correlated_events_adjustment == 15.0
