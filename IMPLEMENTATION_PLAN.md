# Implementation Plan

Built in this order. Each phase must have passing tests before the next begins.

- [x] Phase 1 — Repository, architecture, Docker, PostgreSQL
- [x] Phase 2 — Database models + migrations
- [x] Phase 3 — Dataset ingestion
- [x] Phase 4 — Feature extraction
- [x] Phase 5 — Rule-based detection
- [x] Phase 6 — ML preprocessing and training
- [x] Phase 7 — ML inference
- [x] Phase 8 — Deduction engine
- [x] Phase 9 — Event correlation
- [x] Phase 10 — Risk scoring
- [x] Phase 11 — Incident management
- [x] Phase 12 — REST API
- [x] Phase 13 — Frontend foundation
- [x] Phase 14 — Dashboard
- [x] Phase 15 — Incident investigation UI
- [x] Phase 16 — WebSocket real-time updates
- [x] Phase 17 — Controlled traffic simulator
- [x] Phase 18 — Live telemetry
- [x] Phase 19 — Testing and evaluation
- [x] Phase 20 — Documentation, deployment, final cleanup

## Post-handoff additions

- `start.bat` — a no-Docker, no-Postgres path for machines that can't run Docker Desktop (e.g. no WSL2/virtualization support). Automates venv + dependency setup, points `DATABASE_URL` at local SQLite instead of Postgres, runs migrations, trains ML models if missing, and launches both servers. Verified: migrations, the API, and a full simulator run all work correctly against plain SQLite with zero code changes — only a different `DATABASE_URL`, since every model already used SQLAlchemy's generic `Enum`/`DateTime(timezone=True)` types rather than Postgres-only ones (the same property the in-memory-SQLite test suite already relied on).
- `start_live_capture.bat` — one-click live packet capture: self-elevates via a UAC prompt (packet capture needs Administrator, same as any other capture tool), auto-detects the active network interface (`collector/collectors/live_collector.py --interface auto`, new — previously required knowing an OS-specific device name upfront), and runs with `cwd=backend` specifically so a relative SQLite `DATABASE_URL` resolves to the *same* database file the running backend uses (getting this wrong would've silently written captured traffic into a different, invisible database file).
- **Found and fixed a real bug by testing against actual hardware, not just mocks**: on this real Windows machine (no Npcap installed — the exact state a fresh machine would be in), `capture_flows()` crashed with an unhandled `RuntimeError` instead of failing safely. Scapy raises a plain `RuntimeError` here, not `OSError`/`Scapy_Exception` as the existing except clauses assumed. This was a real gap in the "fails safely" guarantee the docs and tests claimed — the mocked permission/OSError tests never would have caught it. Fixed with a specific except clause and an actionable Npcap-install message; added a regression test using scapy's actual real-world error string, not a synthetic one.
- 6 new collector tests (auto-interface resolution, the fallback-failure path, and the Npcap regression) — 117 backend/collector tests total, all passing.

## Phase 20 notes

- Wrote the remaining docs from section 27's list: `docs/testing.md`, `docs/deployment.md`. Expanded the root `README.md` into a real index (quickstart, doc table, security checklist) instead of the Phase 1 stub.
- Added a root `Makefile` (`dev`, `test`, `migrate`, `seed`, `train`) per spec section 25 — written portably (plain `python`/`npm` assuming an activated venv/installed node_modules) rather than hardcoding this session's Windows venv paths.
- `scripts/seed_dev_data.py`: runs 6 real simulator scenarios through the actual pipeline spread over the last hour, so a fresh `docker compose up` isn't an empty dashboard. Verified against a real Postgres container — including that two "normal" runs legitimately produced LOW-severity, ~20% confidence, unconfirmed incidents (the anomaly detector's documented ~5% false-positive rate), never a fabricated high-severity result.
- **Found and fixed a real gap while building the seed script**: `detection_pipeline.process_window` never persisted `NetworkFlow` rows — only detections/incidents. Every simulated or live window is now recorded to `network_flows` (tagged by `traffic_source`) regardless of whether anything was flagged, which is what the Network Activity page actually needs. This required adding `source_port` to the `FlowLike` contract (threaded through `simulator.py`, `live_collector.py`, and test fixtures) and removing the now-redundant `representative_flow_id` parameter (previously dead code — no caller had ever passed it) in favor of using the real persisted flow's id.
- **Found and fixed a real first-clone deployment gap**: `ml/models/*.joblib` is gitignored (binary artifacts, regenerated via `make train`), but `backend/Dockerfile` was copying that directory from the local filesystem — meaning `docker compose up --build` would work in this session (models already exist on disk) but fail on a fresh clone with no local training run yet. Fixed by having the Docker build itself run both training scripts as a build step, so the primary documented startup command (section 24) is genuinely self-contained. Training and inference remain separate processes (spec section 11) — this happens once at image build, never at request time.
- Security pass: grepped the whole repo (excluding `.venv`/`node_modules`) for hardcoded credential patterns — none in project code. Confirmed no `.env` files exist, only `.env.example` templates. No leftover `TODO`/`FIXME` markers.
- `git init` — the directory wasn't a git repository; left uncommitted per the "only commit when asked" rule.
- Total: 111 backend/collector tests + 15 frontend tests, all passing; `tsc -b` and `npm run build` both clean.

## Phase 19 notes

- Most of section 22's testing requirements were already met incrementally per-phase rather than bolted on at the end — by this point: 109 backend/collector tests (unit: feature extraction, detection rules, deduction, risk scoring, correlation, dataset validation; integration: the full flow→feature→detection→deduction→risk→incident pipeline; API: all endpoints plus a real WebSocket broadcast) and 15 frontend tests (rendering, filters, status changes, the WebSocket hook itself).
- Closed the one explicit gap: added macro one-vs-rest ROC-AUC to the Random Forest evaluation (`ml/training/train_random_forest.py`) — sklearn's `roc_auc_score` requires `labels` to match `predict_proba`'s column order (`model.classes_`, sorted), not the model's declared class list, which isn't documented clearly and would silently misalign scores if gotten wrong.
- Fixed a genuinely noisy but real issue in the new `useWebSocket` tests: firing simulated socket events outside `act()` produces React warnings about untracked state updates — wrapped each in `act()` rather than suppressing the warning.
- Total: 109 backend/collector tests + 15 frontend tests, all passing; `tsc -b` clean.

## Phase 18 notes

- `collector/collectors/live_collector.py` — a standalone process (`python collector/collectors/live_collector.py --interface eth0`), not embedded in the API. Captures a window of packets via scapy, aggregates into per-flow accumulators (packet/byte count, inferred TCP connection state from observed flags — SYN without ACK → `S0`, RST seen → `RSTO`, else `ESTABLISHED`), groups by source IP, and feeds the exact same `detection_pipeline.process_window` used by the simulator and dataset ingestion. No separate "live" detection logic to drift out of sync with what's tested.
- Fails safely per spec section 20: missing scapy, a permission error, or a bad interface all raise `CollectorUnavailable`, which `run()` catches, logs clearly, and exits — it does not crash, retry forever, or silently fabricate data. The API/dashboard/everything else is completely unaffected by this process not running.
- Only this one process needs elevated capture privileges; nothing else in the app does.
- 15 new tests (`collector/tests/test_live_collector.py`) covering flow-key extraction from real scapy packet objects, connection-state inference for every flag combination, and — importantly — the three fail-safe paths (`SCAPY_AVAILABLE=False`, `PermissionError`, `OSError`), verified by mocking rather than requiring actual capture hardware/permissions in CI.
- Did not attempt real packet capture in this environment — sniffing traffic needs a real interface and elevated privileges that a coding sandbox shouldn't be granted for this. The fail-safe behavior above is what's actually verifiable and matters most (per spec section 20's explicit requirement); real hardware verification is a deployment-time step.

## Phase 16-17 notes

- `backend/app/services/simulator.py`: 5 named scenarios (normal, port scan, connection flood, repeated failed connections, traffic anomaly) generating flows shaped like each pattern — deterministic given a seed. Produces flows only; never fabricates a detection or incident directly.
- `POST /api/simulator/run/{scenario}` (`backend/app/api/simulator.py`) is the only thing that runs a scenario, and it does so by calling the exact same `detection_pipeline.process_window` used by every other phase — same code path as real traffic, per spec sections 19/26's explicit requirement not to bypass detection for a fake alert. Not part of the original section-16 API list; added as the simplest defensible way to trigger the simulator from the UI without a separate script/process (documented ambiguous-requirement decision).
- WebSocket broadcasting (`backend/app/api/websocket.py`'s `ConnectionManager`, in place since Phase 12) is now wired to 3 real state changes: `incident.new`, `incident.updated` (correlated into an existing incident — distinguished via `incident.first_seen == observed_at`, avoiding a `process_window` signature change), and `incident.status_updated` (from the `PATCH` endpoint). "Device activity" and "system status" broadcast types from the spec's list are not wired — documented as not yet built rather than faked.
- Frontend: `hooks/useWebSocket.ts` (auto-reconnecting), `components/DemoControls.tsx` (scenario buttons calling the real API), wired into `DashboardPage` so any broadcast triggers a summary reload — verified in the actual browser against a running Docker stack: clicking "Port Scan" created a real incident and the dashboard updated live with no page reload (devices, open incidents, threat distribution chart, and recent detections table all changed).
- Vite's dev proxy needed `ws: true` added explicitly (the string-shorthand proxy form only forwards plain HTTP, not the WebSocket upgrade for `/api/ws/events`).
- 13 new backend tests (`test_simulator.py`, `test_simulator_api.py` — including one that opens a real `TestClient` WebSocket connection and asserts a broadcast arrives from a concurrent HTTP call) and 2 new frontend tests (`DemoControls.test.tsx`).

## Phase 13-15 notes

- Restrained design language per spec sections 2/17: neutral slate backgrounds, thin borders, compact tables, no gradients/glow/animation. Color communicates severity only (`utils/severity.ts`), and every colored badge always carries its label text too — legible without color.
- `layouts/AppLayout.tsx`: sidebar nav on desktop, a horizontal scrollable nav bar on mobile (not a shrunk desktop layout) — matches spec section 18's "convert, don't just shrink" requirement.
- `hooks/useApi.ts`: one small hook for the loading/error/data cycle every list/detail page needs — avoids repeating that boilerplate 5 times.
- Pages built: Dashboard (stat cards, threat distribution bar chart via Recharts, recent detections), Network Activity (traffic table with source-IP filter), Detections (severity filter), Incidents (status filter), Incident Detail (the primary investigation screen — evidence, timeline, status control wired to the real `PATCH` endpoint).
- Verified against the real backend end-to-end in the browser (not just TestClient): seeded real port-scan/DoS/brute-force incidents through the actual pipeline, confirmed every page renders real data, and confirmed both a valid status transition and an invalid one (409 → inline error, not a crash) work through the actual UI.
- Frontend test suite added (Vitest + Testing Library): `SeverityBadge`, `DashboardPage` (loading/success/error), `IncidentsPage` (filter re-fetch, empty state), `IncidentDetailPage` (evidence/timeline rendering, valid status change, invalid-transition error path) — 9 tests, all passing, plus a clean `tsc -b`.
- Found and fixed two real test-environment issues along the way: jsdom has no `ResizeObserver` (needed by Recharts' `ResponsiveContainer` — polyfilled in `setupTests.ts`), and `{incident.incident_number}` interpolated as a sibling JSX text node doesn't match Testing Library's exact-text query (fixed by interpolating into one template string).
- Bumped `react-router-dom` off a version range with a known moderate CVE (open redirect) after `npm audit` flagged it — verified `tsc -b` and the full test suite still pass on the new major version. Remaining `npm audit` findings are all in the Vite/esbuild/Vitest dev-server toolchain (dev-only, not shipped in the production build) — accepted as residual risk, to revisit in Phase 20's security pass.

## Phase 12 notes

- All listed REST endpoints implemented (`backend/app/api/*.py`), thin route handlers only — every query lives in `backend/app/services/queries.py`, status transitions reuse Phase 11's `incident_management.update_status` (invalid transitions → HTTP 409, not a 500).
- `GET /api/devices` needed real data, not fabricated rows — added `backend/app/services/device_tracking.py` (upsert on first/last seen) and wired it into `detection_pipeline.process_window` for every source and destination IP it processes.
- `GET /api/models` reads the real trained metadata JSON from `ml/models/*.json` (Phase 6-7's actual output) and flags which version is currently pinned via `Settings.random_forest_version`/`isolation_forest_version`. `GET /api/rules` introspects the real `RuleEngine.DEFAULT_RULES` instances, including their configured thresholds — nothing here is a hand-written mirror of the code that could drift from it.
- `GET /api/incidents/{id}`'s `timeline` is built from actual linked `IncidentEvidence`/`DetectionEvent` rows (`queries.build_incident_timeline`) — never synthesized entries.
- `WS /api/ws/events` — connection infrastructure only in this phase (accepts/tracks connections, broadcast method ready). Actual broadcast calls get wired in once there's a real event source worth watching live (Phase 16/17, per the spec's own phase ordering).
- Found another real cross-dialect datetime bug while writing `device_tracking.py` — factored the naive/aware normalization out of `incident_management.py` into a shared `app/core/time.py` (`as_utc`) rather than duplicating it.
- 14 new API tests (`backend/tests/test_api.py`) using a shared in-memory SQLite database (via `StaticPool`, so the seeding session and the request session see the same data) and the real detection pipeline to seed data — no hand-inserted fake rows standing in for pipeline output.

## Phase 8-11 notes

- **Deduction engine** (`backend/app/deduction/engine.py`): combines rule matches, ML classification, ML anomaly score, and a caller-supplied "recent related detections" count into one `Deduction` (title, attack_type, confidence, severity, reasons). Deterministic arithmetic, no LLM. An ML-only signal (no rule fired) is always capped at LOW/MEDIUM severity and labeled "unconfirmed" — never treated as confirmed (spec section 6/12).
- **Correlation** (`backend/app/services/correlation.py`): a pure `events_correlate()` predicate (same source, optionally same destination, within a configurable time window) plus a grouping helper. Deliberately does NOT require matching attack_type — a port scan followed by brute-force from the same source is multi-stage activity, one incident not two. Simplification noted inline: anchors against one new event rather than full transitive clustering.
- **Risk scoring** (`backend/app/risk/scoring.py`): severity base + confidence/frequency/affected-assets/anomaly-score/correlated-events adjustments, each capped and individually stored (`RiskFactors`) so the UI can explain a score, not just show it. 0-100, banded per spec section 14.
- **Incident management** (`backend/app/services/incident_management.py`): incident CRUD, evidence linking, and a status-transition state machine (invalid transitions raise `InvalidStatusTransition`). Status changes are recorded via structured logs rather than a new history table, since section 6's schema doesn't define one.
- **Detection pipeline** (`backend/app/services/detection_pipeline.py`): the orchestrator tying all of the above together — this is the one function the traffic simulator (Phase 17) and live capture (Phase 18) will both call, so neither path can bypass real detection to fake a result.
- Found and fixed a real bug during this phase: `Mapped[datetime]` columns need `DateTime(timezone=True)` (added via `Base.type_annotation_map`) or tz-aware Python datetimes silently become naive on round-trip — verified against a real Postgres container, and the initial migration was regenerated to include it (see [docs/database.md](docs/database.md)).
- 25 new tests across 4 files, including a full pipeline integration test that runs real synthetic port-scan traffic end-to-end into a created `Incident` with linked `IncidentEvidence`, and verifies same-source-within-window traffic correlates to one incident while traffic outside the window opens a new one.

## Phase 6-7 notes

- No bundled real-world dataset (CIC-IDS2017/UNSW-NB15 are multi-GB, licensed downloads) — trained on `ml/datasets/synthetic.py`, a reproducible (fixed-seed) generator shaped like each attack category's real signature. **This is clearly documented as a limitation in [docs/ml.md](docs/ml.md) — read it before quoting any metric.**
- `ml/preprocessing/vectorize.py` is the one feature→vector mapping used by both training and `backend/app/ml/inference.py`, preventing train/serve skew.
- Random Forest (4-class) and Isolation Forest (normal-only, unsupervised) trained and saved with real, genuinely-computed metrics under `ml/models/*.json` — Random Forest hit perfect separation on synthetic data (documented as an artifact of clean synthetic generation, not a real-world claim); Isolation Forest's flag rate tracks its configured contamination on normal traffic and flags attack-shaped traffic almost always.
- `backend/app/ml/model_registry.py` loads a pinned model version (`Settings.random_forest_version`/`isolation_forest_version`) — training and inference are separate processes, the backend never trains.
- `backend/app/ml/inference.py` only predicts (`MLPrediction`/`MLDetectionResult`) — it does not decide anything is an attack; that's the deduction engine's job (Phase 8).
- Docker build context changed to the repo root (`docker-compose.yml`, `backend/Dockerfile`) so the backend image can include `ml/preprocessing` + `ml/models` as a sibling of `backend/`, matching local dev's directory layout exactly (verified: full `docker compose up` boots all 3 services, health check reports real DB connectivity, and ML inference runs correctly inside the container).
- 4 new tests (`backend/tests/test_ml_inference.py`), skipped gracefully if models aren't present.

## Phase 5 notes

- `backend/app/detection/rules/` — one class per rule (`PortScanRule`, `ConnectionFloodRule`, `RepeatedAuthFailureRule`, `TrafficAnomalyRule`), each with configurable thresholds via constructor args and a plain, documented confidence formula (not ML — deliberately simple arithmetic so results are reproducible and explainable).
- Every rule returns `RuleMatch | None` with an `evidence: list[str]` — never a bare boolean, per spec section 9.
- `TrafficAnomalyRule` and the baseline-aware path of `ConnectionFloodRule` require a baseline and stay silent without one, rather than guessing at "normal."
- `RuleEngine` (`backend/app/detection/engine.py`) runs the full rule set and returns every match — a single flow can trip more than one rule; correlation (Phase 9) decides if that's one incident or several.
- 9 new tests (`backend/tests/test_detection_rules.py`), including one proving `RepeatedAuthFailureRule` and `PortScanRule` are mutually exclusive on the same failed-connection signal (few targets vs. many).

## Phase 4 notes

- `backend/app/services/feature_extraction.py` — the single feature-computation path shared by ingestion, ML training/evaluation, and detection (spec section 8's "avoid train/serve skew" requirement). Pure function, no DB/ORM dependency, takes any `FlowLike` objects.
- Validates via guard clauses (empty input → zeroed features, non-positive window → `ValueError`) rather than silently producing garbage rates.
- `FAILED_CONNECTION_STATES` documents the Zeek/CICFlowMeter connection-state assumption behind `failed_connection_ratio`.

## Phase 3 notes

- `collector/` is a standalone package (no DB/backend dependency) so adapters are unit-testable in isolation: `collector/schema.py` (NormalizedFlow, with validation for negative counts, non-finite duration, out-of-range ports), `collector/parsers/{cic_ids,unsw_nb15}.py` (dataset-specific column mapping), `collector/collectors/dataset_collector.py` (CSV streaming + adapter dispatch by name).
- Adding a new dataset means writing one adapter class — nothing else in the pipeline changes (open/closed via the `ADAPTERS` registry in `dataset_collector.py`).
- `scripts/ingest_dataset.py` is the only piece that bridges collector output into the backend DB — it's the sole place that imports both `collector` and `app.*`, keeping the two packages independently testable. Verified end-to-end against a real Postgres container: rows land in `network_flows` tagged `source=DATASET`, never as `LIVE`.
- 13 tests (`collector/tests/`), all passing.

## Phase 2 notes

- SQLAlchemy 2.0-style models for all 7 entities (`backend/app/models/`), Alembic migrations (`backend/alembic/`).
- Verified the full `upgrade head` → `downgrade base` → `upgrade head` cycle against a real Postgres container — the autogenerated downgrade doesn't drop Postgres ENUM types on its own, so that's added explicitly in the migration (would otherwise break re-upgrade with "type already exists").
- `backend/tests/test_models.py` round-trips Device/Incident through an in-memory SQLite engine so model tests don't need Postgres running.

## Phase 1 notes

- Backend: FastAPI + SQLAlchemy skeleton, one real endpoint (`GET /api/system/health`) that pings Postgres — not a placeholder, it reports actual DB connectivity.
- Frontend: Vite + React + TS + Tailwind skeleton that calls the health endpoint and renders the result, proving the full stack is wired end-to-end.
- No detection/ML/dashboard logic yet — those are separate phases and would be placeholder code if added now.
