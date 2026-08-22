# Testing

## Running everything

```bash
make test
```

Or individually:

```bash
# Backend + collector (Python)
cd backend && pip install -r requirements.txt   # once
python -m pytest ../backend ../collector -q     # from backend/, or:
python -m pytest backend collector -q           # from the repo root

# Frontend
cd frontend && npm install                      # once
npm run test
```

As of the last full run: **111 backend/collector tests**, **15 frontend tests**, all passing; `tsc -b` clean.

## What's covered, and where

| Layer | File(s) | What it proves |
|---|---|---|
| Feature extraction | `backend/tests/test_feature_extraction.py` | Aggregation math, empty-input and invalid-window guard clauses, protocol distribution sums to 1 |
| Dataset adapters | `collector/tests/test_cic_ids.py`, `test_unsw_nb15.py`, `test_dataset_collector.py` | Valid rows parse correctly; malformed rows are skipped, not crashed on |
| Rule engine | `backend/tests/test_detection_rules.py` | Each rule fires on its shaped traffic and stays silent on benign traffic; Port Scan vs. Repeated Auth Failure are mutually exclusive on the same failed-connection signal |
| ML inference | `backend/tests/test_ml_inference.py` | The real trained models predict a known class and correctly flag port-scan-shaped traffic — skipped gracefully if models aren't present |
| Deduction engine | `backend/tests/test_deduction_engine.py` | No signal → no deduction; rule evidence carried through; ML corroboration raises confidence (disagreement doesn't); ML-only findings capped below HIGH severity and always labeled unconfirmed |
| Correlation | `backend/tests/test_correlation.py` | Same-source/time-window matching; different attack types from the same source still correlate (multi-stage activity) |
| Risk scoring | `backend/tests/test_risk_scoring.py` | Band boundaries, each factor individually reported, score clamped to [0, 100] |
| Incident management | `backend/tests/test_incident_management.py` | Incident-number formatting, evidence linking, the status state machine (invalid transitions raise, same-status is a no-op) |
| Full pipeline (integration) | `backend/tests/test_detection_pipeline.py` | Real synthetic traffic → features → rules + ML → deduction → risk → a created `Incident` with linked evidence; same-source-in-window correlates to one incident, outside the window opens a new one; every flow is persisted to `network_flows` regardless of outcome |
| Simulator | `backend/tests/test_simulator.py` | Deterministic given a seed; every scenario produces flows shaped for its rule |
| Live collector | `collector/tests/test_live_collector.py` | Flow-key/flag parsing against real `scapy` packet objects; the three fail-safe paths (no scapy, `PermissionError`, `OSError`) — verified by mocking, not real capture hardware |
| REST API | `backend/tests/test_api.py`, `test_simulator_api.py` | Every endpoint, using the real pipeline to seed data (not hand-inserted fake rows); a real `TestClient` WebSocket connection receiving a broadcast from a concurrent HTTP call |
| Frontend | `frontend/src/**/*.test.tsx`, `useWebSocket.test.ts` | Dashboard rendering (loading/success/error), incident/detection filters re-fetching, a valid and an invalid (409) status transition through the actual UI, the WebSocket hook's connect/message/reconnect behavior |

## ML evaluation

Confusion matrix, precision/recall/F1, and ROC-AUC are computed by the training scripts themselves (`ml/training/*.py`) against a real train/test split — see [docs/ml.md](ml.md) for the numbers and, importantly, why they describe synthetic-data separability rather than real-world accuracy.

## Notable test-design decisions

- **In-memory SQLite for anything that doesn't need Postgres-specific behavior.** Every model uses SQLAlchemy's generic `Enum`/`DateTime(timezone=True)` types (not Postgres-only ones), so `Base.metadata.create_all()` against `sqlite:///:memory:` works — the full test suite runs in seconds with no database server needed. API tests share one in-memory DB across the seeding session and the request session via `StaticPool` (see `backend/tests/conftest.py`).
- **Tests assert guarantees, not incidental model behavior.** `test_detection_pipeline.py`'s benign-traffic test and `test_simulator_api.py`'s normal-scenario test don't assert "no incident is ever created" — the anomaly detector has a real, documented ~5% false-positive rate, so occasionally flagging normal-looking traffic is correct behavior, not a bug. What they assert instead is the actual safety guarantee: an ML-only signal can never produce a HIGH/CRITICAL incident.
- **Fail-safe paths are tested by mocking, not by requiring root/hardware.** The live collector's permission/interface/missing-dependency failures are exercised via `monkeypatch`, which is what's actually verifiable in CI — a coding sandbox or CI runner shouldn't be granted real packet-capture privileges just to test an error path.
