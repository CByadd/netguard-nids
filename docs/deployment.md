# Deployment

## No Docker, no Postgres install

`start.bat` (Windows) automates the whole non-Docker setup: creates the backend venv, installs dependencies, points `DATABASE_URL` at a local SQLite file (`backend/dev.db`) instead of Postgres, runs migrations, trains the ML models if missing, installs frontend dependencies, and launches both servers.

This works because every model uses SQLAlchemy's generic `Enum`/`DateTime(timezone=True)` types rather than Postgres-only ones (the same property that lets the test suite run against in-memory SQLite — see [testing.md](testing.md)) — verified directly: migrations, the API, and a full simulator run all work correctly against plain SQLite with zero code changes, just a different `DATABASE_URL`.

Use this path when Docker isn't available (e.g., virtualization/WSL2 not supported on the machine) or installing Postgres is more setup than wanted for a one-off run. Docker Compose (below) remains the closer-to-production path since it uses the real Postgres the spec calls for.

## Local development (Docker Compose)

```bash
docker compose up --build
```

Starts three services:

- `postgres` (16-alpine) — persists to a named volume
- `backend` — runs `alembic upgrade head` automatically on container start, then serves on `:8000`
- `frontend` — Vite dev server on `:5173`, proxies `/api/*` (including the WebSocket) to the backend

The backend's Docker build context is the **repo root**, not `backend/` — this is deliberate: the image needs `ml/preprocessing` and `ml/models` copied in as siblings of `backend/`, matching the exact directory depth `app/core/config.py`'s `ml_models_dir` default assumes locally (see `backend/Dockerfile`'s comments). If you ever move `backend/app` to a different depth, that default breaks — either fix the `parents[N]` call or set `ML_MODELS_DIR` explicitly.

### First run

The database starts empty. Populate it either by:

```bash
docker exec <backend-container> python scripts/seed_dev_data.py
```

or through the UI's "Demo Mode" panel on the dashboard, which calls the same simulator scenarios through the real pipeline.

## Environment variables

Set via `backend/.env` (copy from `backend/.env.example`) for local dev, or as container environment variables in `docker-compose.yml` / your orchestrator for other environments.

| Variable | Default | Notes |
|---|---|---|
| `DATABASE_URL` | `postgresql+psycopg://nids:nids@localhost:5432/nids` | Never commit real credentials — this default is a local-dev placeholder |
| `CORS_ORIGINS` | `["http://localhost:5173"]` | JSON list; restrict to your actual frontend origin(s) in production |
| `ML_MODELS_DIR` | computed from file location | Override if the deployed layout doesn't match the repo's directory depth |
| `RANDOM_FOREST_VERSION` / `ISOLATION_FOREST_VERSION` | `1.0.0` | Which trained model version the backend loads — pin this explicitly for reproducible deployments |
| `LOG_LEVEL` | `INFO` | |

## Training models before deploying

Training and inference are separate processes (spec section 11) — the backend never trains. Before deploying (or after changing the synthetic dataset / adding a real one):

```bash
python ml/training/train_random_forest.py
python ml/training/train_isolation_forest.py
```

This writes `ml/models/{name}_v{version}.joblib` + `.json`. Bump `MODEL_VERSION` in the training script and the corresponding `Settings` field if you want to keep an old version loadable alongside a new one.

## Migrations

Applied automatically by the backend container's startup command. To run manually:

```bash
cd backend
alembic upgrade head
```

See [docs/database.md](database.md) for a note on why the initial migration's `downgrade()` needed a manual fix for Postgres `ENUM` type cleanup.

## Live packet capture (optional)

`collector/collectors/live_collector.py` is a separate process — it is **not** started by `docker compose up` and does not run inside the backend container. It needs its own elevated capture privileges (root, or Npcap on Windows), which the rest of the app deliberately does not require. Run it against the same `DATABASE_URL` as the backend:

```bash
pip install -r collector/requirements.txt
python collector/collectors/live_collector.py --interface eth0
# or omit --interface (or pass "auto") to use scapy's default —
# the interface on the machine's default route
python collector/collectors/live_collector.py
```

On Windows, `start_live_capture.bat` wraps this: it self-elevates via a UAC prompt, auto-detects the interface, and — importantly — runs with `cwd=backend` so a relative SQLite `DATABASE_URL` resolves to the exact same database file the running backend server uses (running it from a different working directory would silently write to a different, invisible SQLite file).

If capture can't start (missing privileges, bad interface, scapy not installed), it logs why and exits — the API, dashboard, and everything else keep running unaffected. On Windows specifically, scapy raises a plain `RuntimeError` (not `OSError`) when Npcap isn't installed; this is caught with a message pointing at the Npcap installer, found by testing against a real Windows machine without Npcap rather than by mocking.

## Security posture

See the "Security" section of the root [README.md](../README.md) for the checklist against spec section 21; noted here because it's deployment-relevant:

- No hard-coded credentials anywhere in the repo — `backend/.env.example` and root `.env.example` are placeholders only.
- `CORS_ORIGINS` defaults to localhost; must be tightened for any non-local deployment.
- The frontend's `npm audit` currently reports findings confined to the Vite/esbuild/Vitest **dev-server** toolchain (not shipped in the production `npm run build` output) — accepted as residual risk for a dev-only surface; re-run `npm audit` before upgrading dependencies and address anything that lands in a runtime (`dependencies`, not `devDependencies`) package.
