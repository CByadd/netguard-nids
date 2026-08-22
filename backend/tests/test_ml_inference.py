import pytest

from app.ml import model_registry
from app.ml.inference import run_ml_detection
from app.services.feature_extraction import TrafficFeatureSet

pytestmark = pytest.mark.skipif(
    not model_registry.Path(model_registry.settings.ml_models_dir).exists(),
    reason="trained models not present; run ml/training/*.py first",
)


def test_classifier_predicts_a_known_class():
    features = TrafficFeatureSet(
        packets_per_second=2.0,
        bytes_per_second=200.0,
        unique_destination_ports=2,
        unique_destination_addresses=1,
        failed_connection_ratio=0.05,
        connection_frequency=1.0,
        flow_duration=1.0,
        protocol_distribution={"TCP": 0.8, "UDP": 0.2},
    )
    result = run_ml_detection(features)

    assert result.classification.prediction in {"normal", "port_scan", "brute_force", "dos"}
    assert isinstance(result.classification.prediction, str)
    assert 0.0 <= result.classification.confidence <= 1.0
    assert result.anomaly.prediction in {"normal", "anomaly"}


def test_port_scan_shaped_traffic_is_flagged_by_both_models():
    features = TrafficFeatureSet(
        packets_per_second=30.0,
        bytes_per_second=1500.0,
        unique_destination_ports=80,
        unique_destination_addresses=2,
        failed_connection_ratio=0.9,
        connection_frequency=40.0,
        flow_duration=0.05,
        protocol_distribution={"TCP": 0.95, "UDP": 0.05},
    )
    result = run_ml_detection(features)

    assert result.classification.prediction == "port_scan"
    assert result.anomaly.prediction == "anomaly"
