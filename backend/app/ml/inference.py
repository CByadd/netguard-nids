"""Runs the pinned, pre-trained models against one feature set.

This module only predicts — it never decides "this is an attack." That
call belongs to the deduction engine (Phase 8), which weighs ML output
alongside rule evidence. A raw ModelPrediction is never treated as a
confirmed detection on its own (spec section 6).
"""

import sys
from dataclasses import dataclass
from pathlib import Path

# ml/ is a sibling top-level package (not installed), same cross-package
# import pattern as scripts/ingest_dataset.py — see docs/architecture.md.
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from ml.preprocessing.vectorize import vectorize  # noqa: E402

from app.ml.model_registry import get_isolation_forest, get_random_forest  # noqa: E402
from app.services.feature_extraction import TrafficFeatureSet  # noqa: E402


@dataclass
class MLPrediction:
    model_name: str
    model_version: str
    prediction: str
    confidence: float
    anomaly_score: float | None


@dataclass
class MLDetectionResult:
    classification: MLPrediction
    anomaly: MLPrediction


def classify(features: TrafficFeatureSet) -> MLPrediction:
    loaded = get_random_forest()
    x = [vectorize(features)]
    predicted_class = str(loaded.model.predict(x)[0])
    confidence = float(max(loaded.model.predict_proba(x)[0]))

    return MLPrediction(
        model_name=loaded.name,
        model_version=loaded.version,
        prediction=predicted_class,
        confidence=round(confidence, 4),
        anomaly_score=None,
    )


def detect_anomaly(features: TrafficFeatureSet) -> MLPrediction:
    loaded = get_isolation_forest()
    x = [vectorize(features)]
    is_anomaly = loaded.model.predict(x)[0] == -1

    # decision_function: positive = normal side, negative = anomaly side of
    # the boundary. Inverted here so a higher anomaly_score always means
    # "more anomalous" everywhere else in the app.
    anomaly_score = float(-loaded.model.decision_function(x)[0])
    confidence = float(min(1.0, abs(anomaly_score) * 2))

    return MLPrediction(
        model_name=loaded.name,
        model_version=loaded.version,
        prediction="anomaly" if is_anomaly else "normal",
        confidence=round(confidence, 4),
        anomaly_score=round(anomaly_score, 4),
    )


def run_ml_detection(features: TrafficFeatureSet) -> MLDetectionResult:
    return MLDetectionResult(classification=classify(features), anomaly=detect_anomaly(features))
