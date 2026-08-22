"""Trains the Random Forest traffic classifier on the synthetic dataset and
saves a versioned model + metadata under ml/models/.

Usage: python ml/training/train_random_forest.py
Run from the repo root with backend/.venv activated (shares its
scikit-learn/numpy install — see docs/ml.md for why).
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support, roc_auc_score
from sklearn.model_selection import train_test_split

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from ml.datasets.synthetic import CLASSES, generate_dataset  # noqa: E402
from ml.preprocessing.vectorize import FEATURE_NAMES, vectorize  # noqa: E402

MODEL_NAME = "random_forest"
MODEL_VERSION = "1.0.0"
MODELS_DIR = Path(__file__).resolve().parent.parent / "models"

TRAINING_DATASET_DESCRIPTION = (
    "synthetic-v1 (n_per_class=250, seed=42) — see ml/datasets/synthetic.py; "
    "NOT a real-world dataset, see docs/ml.md for limitations"
)


def main() -> None:
    samples = generate_dataset(n_per_class=250, seed=42)
    X = [vectorize(s.features) for s in samples]
    y = [s.label for s in samples]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    model = RandomForestClassifier(n_estimators=100, random_state=42, class_weight="balanced")
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_test, y_pred, labels=CLASSES, zero_division=0
    )
    macro_precision, macro_recall, macro_f1, _ = precision_recall_fscore_support(
        y_test, y_pred, labels=CLASSES, average="macro", zero_division=0
    )
    cm = confusion_matrix(y_test, y_pred, labels=CLASSES)

    # One-vs-rest macro ROC-AUC — meaningful here since every class has
    # multiple test samples; would need care (or to be skipped) on a
    # dataset with a near-empty class.
    y_proba = model.predict_proba(X_test)
    # labels must match the column order of predict_proba, which follows
    # model.classes_ (sorted), not CLASSES' declared order.
    roc_auc = roc_auc_score(
        y_test, y_proba, labels=model.classes_, multi_class="ovr", average="macro"
    )

    per_class_metrics = {
        label: {"precision": p, "recall": r, "f1": f}
        for label, p, r, f in zip(CLASSES, precision, recall, f1)
    }

    evaluation_metrics = {
        "macro_precision": round(float(macro_precision), 4),
        "macro_recall": round(float(macro_recall), 4),
        "macro_f1": round(float(macro_f1), 4),
        "macro_roc_auc_ovr": round(float(roc_auc), 4),
        "per_class": {
            label: {k: round(float(v), 4) for k, v in m.items()}
            for label, m in per_class_metrics.items()
        },
        "confusion_matrix": cm.tolist(),
        "confusion_matrix_labels": CLASSES,
        "test_set_size": len(y_test),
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
        "classes": CLASSES,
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
