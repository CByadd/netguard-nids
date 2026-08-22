# Deduction Engine

`backend/app/deduction/engine.py`

The deduction engine turns raw evidence (rule matches + ML predictions + recent related-activity history) into one labeled, explained conclusion. It is plain, deterministic arithmetic — **no LLM is involved in producing a label, confidence, or reason.** Same input always yields the same output.

## Inputs (`DeductionInput`)

- `rule_matches: list[RuleMatch]` — from the rule engine (Phase 5), each already carrying its own evidence
- `ml_classification: MLPrediction | None` — Random Forest output
- `ml_anomaly: MLPrediction | None` — Isolation Forest output
- `recent_related_detection_count: int` — a proxy for "historical events" / "related source activity" (spec section 12); the caller (the detection pipeline, which has DB access) supplies this so the deduction engine itself stays DB-free and unit-testable

## Two paths

**Rule-driven** (`_deduce_from_rules`): if any rule fired, the highest-severity/highest-confidence match becomes primary. Its category maps to a human title (e.g. `reconnaissance` → "Potential Port Scanning Activity"). Evidence from *every* matching rule is combined into `reasons`. If the ML classifier's predicted class matches what the rule category implies (`_CATEGORY_TO_ML_CLASS`), that's independent corroboration — confidence gets a small, capped boost and a reason line is added explaining exactly that. Same for the anomaly detector agreeing on an "anomaly" category rule. Historical activity contributes a final capped boost.

**ML-only** (`_deduce_from_ml_only`): no rule fired, but the classifier predicted a non-"normal" class or the anomaly detector flagged the traffic. Per spec section 6 — *"never treat an ML prediction alone as a confirmed attack"* — this path is capped at LOW/MEDIUM severity, uses a distinctly lower confidence multiplier (0.6x / 0.5x of the raw model confidence), and the title always says "unconfirmed by rules." If neither model says anything unusual, the result is `None` — no deduction, nothing to show.

## Why this split matters

A rule match is evidence a human wrote and can audit (thresholds, evidence strings). An ML prediction is a statistical signal that can be wrong in ways that are hard to explain. Keeping them as two clearly different confidence regimes — rather than blending them into one opaque score — is what makes an Incident's confidence number mean something specific when an investigator reads it.

## Testing

`backend/tests/test_deduction_engine.py` covers: no-signal → no deduction, rule-only deduction carries its evidence and severity, ML corroboration raising confidence (and disagreement *not* corroborating), historical activity raising and capping confidence, and the ML-only path being capped below HIGH severity and always labeled unconfirmed.
