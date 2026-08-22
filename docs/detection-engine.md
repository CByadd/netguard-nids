# Rule-Based Detection Engine

`backend/app/detection/`

## Design

Each rule (`backend/app/detection/rules/*.py`) is a small class with:

- `rule_id`, `name`, `description`, `category`, `severity` — static metadata
- configurable thresholds via `__init__` (so operators can tune sensitivity without touching rule logic)
- `evaluate(context: RuleContext) -> RuleMatch | None`

A `RuleMatch` always carries `evidence: list[str]` — human-readable strings explaining *why* it fired, never a bare `matched=True`. This is what lets the deduction engine (Phase 8) and the incident UI show reasons instead of a black-box verdict.

`RuleContext` wraps a `TrafficFeatureSet` (from `app/services/feature_extraction.py`) plus optional baseline packet/byte rates. Rules that need a baseline and don't get one return `None` rather than guessing at what "normal" looks like.

`RuleEngine` (`backend/app/detection/engine.py`) runs every registered rule and returns every match. More than one rule can legitimately fire on the same traffic (e.g. a flood that's also a baseline deviation) — deciding whether that's one incident or several is correlation's job (Phase 9), not the rule engine's.

## Rules implemented

| Rule | Category | Key signal | Distinguished from |
|---|---|---|---|
| Port Scan | reconnaissance | many unique destination ports + high failure ratio | Repeated Auth Failure (few ports) |
| Connection Flood | denial_of_service | absolute connection-rate threshold, sharpened by baseline deviation if available | — |
| Repeated Authentication Failures | brute_force | ≤2 unique ports + high failure ratio + sustained attempts | Port Scan (many ports) |
| Traffic Anomaly | anomaly | packet/byte rate deviates from baseline by a configurable ratio | requires a baseline; silent without one |

## Confidence

Confidence is a small, deliberately simple formula per rule (e.g. how far a metric exceeds its threshold), not a learned score — reproducibility was prioritized over precision. See each rule file for its exact formula; none of them claim more than 0.99 confidence, since a rule alone is evidence, not proof.

## Testing

`backend/tests/test_detection_rules.py` covers: each rule firing on its shaped traffic, staying silent on benign traffic, and the two rules most likely to be confused (Port Scan vs. Repeated Auth Failure) being mutually exclusive on the same underlying failed-connection signal.
