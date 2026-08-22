# Machine Learning Layer

## Models

- **Random Forest** (`ml/training/train_random_forest.py`) — supervised classifier over 4 classes: `normal`, `port_scan`, `brute_force`, `dos`.
- **Isolation Forest** (`ml/training/train_isolation_forest.py`) — unsupervised anomaly detector, trained on normal-only traffic.

Both consume the same 10-dimensional feature vector produced by `ml/preprocessing/vectorize.py` (packet/byte rates, unique destination ports/addresses, failed-connection ratio, connection frequency, flow duration, TCP/UDP/other protocol ratios). That vectorizer is the single feature-preprocessing path shared by training and inference (`backend/app/ml/inference.py` imports the exact same function) — this is what prevents train/serve skew.

Training and inference are separate processes (spec section 11): `ml/training/*.py` scripts produce a versioned `.joblib` + `.json` metadata pair under `ml/models/`; `backend/app/ml/model_registry.py` only ever loads a pinned version (`Settings.random_forest_version` / `isolation_forest_version`), it never trains.

## Training data — read this before trusting the numbers

**There is no bundled real-world dataset.** CIC-IDS2017 / CSE-CIC-IDS2018 / UNSW-NB15 are multi-gigabyte downloads under their own license terms, so they aren't fetched automatically. Phase 3's dataset adapters (`collector/parsers/`) exist so any of them *can* be ingested when available, but the models shipped in `ml/models/` are trained on `ml/datasets/synthetic.py` — feature vectors sampled from distributions shaped like each attack category's known signature (same thresholds the rule engine uses in `backend/app/detection/rules/`), with a fixed seed for reproducibility.

**What this means for the numbers below:**
- They are genuinely computed (real train/test split, real `sklearn` metrics) — not fabricated.
- They describe how well a model separates *these synthetic shapes*, not real-world traffic. A Random Forest trained on cleanly-generated synthetic classes routinely achieves perfect or near-perfect separation because the classes don't have real-world noise, overlap, or adversarial evasion built in.
- Retrain against a real dataset before drawing any conclusion about real-world detection capability. The pipeline (adapter → normalize → `extract_features` → `vectorize` → train) is designed to make that a drop-in swap, not a rewrite.

## Random Forest — latest evaluation

Regenerate with `python ml/training/train_random_forest.py` (writes fresh metrics to `ml/models/random_forest_v1.0.0.json`):

- Macro precision / recall / F1: 1.0 / 1.0 / 1.0 on a held-out 25% split (stratified, `random_state=42`)
- Macro ROC-AUC (one-vs-rest): 1.0
- Confusion matrix: perfectly diagonal across all 4 classes

A perfect score here is a ceiling of the synthetic generator's separability, not a claim about production accuracy — see the section above.

## Isolation Forest — latest evaluation

Regenerate with `python ml/training/train_isolation_forest.py`. Evaluated as anomaly-flag rate per class (not precision/recall — Isolation Forest has no ground-truth labels during training):

| Class | Flag rate |
|---|---|
| normal | ~0.07 (tracks the configured `contamination=0.05`) |
| port_scan | ~1.00 |
| brute_force | ~0.98 |
| dos | ~1.00 |

`normal`'s flag rate tracking close to the configured contamination is the correct sanity check for this model type — it's not overfiring on the traffic it was trained to consider normal.

## Never treated as a verdict on its own

`backend/app/ml/inference.py` only predicts. Whether a `ModelPrediction` contributes to a `DetectionEvent` or an `Incident` is decided by the deduction engine (Phase 8), which weighs it alongside rule evidence — see `docs/deduction-engine.md`.
