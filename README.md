# Network Intrusion Deduction System (NIDS)

A network intrusion detection and deduction system: monitors traffic, extracts flow features, runs rule-based and ML detection, correlates related events, produces an evidence-backed deduction, scores risk, and manages incidents through a security dashboard.

Built as a genuine cybersecurity engineering project — detection rules produce explicit evidence, ML predictions are never treated as confirmed attacks on their own, dataset/simulated/live traffic are never conflated, and the demo mode runs real traffic through the real pipeline rather than animating fake alerts.

See [docs/architecture.md](docs/architecture.md) for the pipeline and component boundaries, [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) for build sequencing and per-phase notes (including the real bugs found and fixed along the way), and the table below for everything else.

## Quickstart

**No Docker? No Postgres install? On Windows, just double-click [`start.bat`](start.bat).** It only needs Python and Node.js installed — everything else (venv, dependencies, database, ML models) is set up automatically on first run, using SQLite instead of Postgres so there's no database server to install. It opens two windows (backend + frontend) and your browser at http://localhost:5173.

With Docker:

```bash
docker compose up --build
```

- Backend: http://localhost:8000/api/system/health (interactive API docs at `/docs`)
- Frontend: http://localhost:5173

Either way, the database starts empty. Populate it with the real pipeline's own output — click a scenario button in the dashboard's "Demo Mode" panel, or run `python scripts/seed_dev_data.py` (inside the backend container if using Docker: `docker exec <backend-container-name> python scripts/seed_dev_data.py`).

### Real live traffic (optional)

To detect *actual* network traffic instead of simulated scenarios, double-click [`start_live_capture.bat`](start_live_capture.bat) (after `start.bat` has set things up). It needs [Npcap](https://npcap.com/#download) installed first, then self-elevates (packet capture always needs Administrator) and auto-detects your active network interface — no manual configuration. It feeds into the same database and detection pipeline as everything else; see [docs/deployment.md](docs/deployment.md) for details.

## Development (without Docker)

Backend:

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Train the ML models (writes to `ml/models/`, needed before the backend can run inference):

```bash
python ml/training/train_random_forest.py
python ml/training/train_isolation_forest.py
```

## Tests

```bash
make test
```

or individually — see [docs/testing.md](docs/testing.md) for the full breakdown of what's covered and why. 111 backend/collector tests + 15 frontend tests, all passing as of the last full run.

## Documentation

| Doc | Covers |
|---|---|
| [user-guide.md](docs/user-guide.md) | **Start here if you're using or evaluating the app** — what each page shows, how to read severity/confidence/risk score, Demo Mode |
| [architecture.md](docs/architecture.md) | Pipeline diagram, component boundaries, why they're split this way |
| [database.md](docs/database.md) | Schema, migrations, a real Postgres-enum-type bug that was found and fixed |
| [detection-engine.md](docs/detection-engine.md) | The 4 rules, their evidence/confidence model |
| [ml.md](docs/ml.md) | Models, training data, and — importantly — the limitations of a synthetic dataset |
| [deduction-engine.md](docs/deduction-engine.md) | How rule + ML evidence becomes one labeled, explained conclusion |
| [api.md](docs/api.md) | Every endpoint, error handling |
| [testing.md](docs/testing.md) | What's tested, where, and some non-obvious test-design decisions |
| [deployment.md](docs/deployment.md) | Docker Compose, env vars, live capture, security posture |

## Security

Per spec section 21 — a checklist, not a claim of a completed audit:

- No hard-coded credentials; all config is environment-based (`backend/.env.example`, root `.env.example` are placeholders only)
- Database access is parameterized throughout (SQLAlchemy ORM — no raw string-interpolated SQL anywhere in the codebase)
- Input validation at every trust boundary: Pydantic schemas on all API request/response bodies, dataset adapters validate and skip malformed rows rather than crash, feature extraction rejects non-finite/negative values
- Errors don't leak internals: unhandled exceptions return FastAPI's default 500 (stack traces go to application logs, never the HTTP response); expected failure modes (invalid status transition, missing resource) return specific 404/409s with a plain-language reason
- CORS is explicitly configured and restricted to a configured origin list (not `*`)
- Structured logging (Python's `logging`, configured in `app/main.py`) for collector failures, API errors, detection execution, model loading, DB errors, and WebSocket connections — see spec section 23
- `npm audit` on the frontend: the one runtime-dependency finding (a `react-router-dom` open-redirect CVE) was fixed by upgrading; remaining findings are confined to the Vite/esbuild/Vitest dev-server toolchain (not shipped in the production build) — see [docs/deployment.md](docs/deployment.md) for the full note
- Live packet capture is the only component that needs elevated privileges, and it's a separate, optional process — the API, dashboard, and everything else run without root/Administrator
