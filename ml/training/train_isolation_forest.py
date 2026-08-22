"""Trains the Isolation Forest anomaly detector on normal-only synthetic
traffic and saves a versioned model + metadata under ml/models/.

Isolation Forest is unsupervised: it learns the shape of "normal" and
flags anything that doesn't fit. Evaluation here is therefore a per-class
flag rate (how often each traffic type gets flagged anomalous), not
precision/recall against a supervised label — that's the honest framing
for this model type; see docs/ml.md.

Usage: python ml/training/train_isolation_forest.py
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
from sklearn.ensemble import IsolationForest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from ml.datasets.synthetic import CLASSES, generate_dataset  # noqa: E402
from ml.preprocessing.vectorize import FEATURE_NAMES, vectorize  # noqa: E402

MODEL_NAME = "isolation_forest"
MODEL_VERSION = "1.0.0"
MODELS_DIR = Path(__file__).resolve().parent.parent / "models"
CONTAMINATION = 0.05

TRAINING_DATASET_DESCRIPTION = (
    "synthetic-v1 normal-only traffic (n=250, seed=42) — see "
    "ml/datasets/synthetic.py; NOT a real-world dataset, see docs/ml.md"
)


def main() -> None:
    samples = generate_dataset(n_per_class=250, seed=42)
    normal_samples = [s for s in samples if s.label == "normal"]

    X_train = [vectorize(s.features) for s in normal_samples]

    model = IsolationForest(contamination=CONTAMINATION, random_state=42, n_estimators=100)
    model.fit(X_train)

    # Evaluate against a held-out mix of every class: fraction of each
    # class the model calls anomalous (predict() returns -1 for anomaly).
    eval_samples = generate_dataset(n_per_class=100, seed=123)
    flag_rate_by_class = {}
    for label in CLASSES:
        class_samples = [s for s in eval_samples if s.label == label]
        X = [vectorize(s.features) for s in class_samples]
        predictions = model.predict(X)
        flagged = int((predictions == -1).sum())
        flag_rate_by_class[label] = round(flagged / len(class_samples), 4)

    evaluation_metrics = {
        "contamination": CONTAMINATION,
        "anomaly_flag_rate_by_class": flag_rate_by_class,
        "note": (
            "normal's flag rate should track ~contamination; attack classes "
            "should be flagged far more often. This is not a precision/recall "
            "metric — Isolation Forest is unsupervised."
        ),
    }

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    model_file = MODELS_DIR / f"{MODEL_NAME}_v{MODEL_VERSION}.joblib"
    joblib.dump(model, model_file)

    metadata = {
        "model_name": MODEL_NAME,
        "version": MODEL_VERSION,
        "training_dataset": TRAINING_DATASET_DESCRIPTION,
        "training_date": datetime.now(timezone.utc).isoformat(),
        "feature_list": FEATURE_NAMES,
        "evaluation_metrics": evaluation_metrics,
        "model_file": model_file.name,
        "preprocessing": "ml.preprocessing.vectorize.vectorize",
    }
    metadata_file = MODELS_DIR / f"{MODEL_NAME}_v{MODEL_VERSION}.json"
    metadata_file.write_text(json.dumps(metadata, indent=2))

    print(f"Saved model to {model_file}")
    print(f"Saved metadata to {metadata_file}")
    print(json.dumps(evaluation_metrics, indent=2))


if __name__ == "__main__":
    main()
