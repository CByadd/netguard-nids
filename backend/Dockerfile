# Build context is the repo root (see docker-compose.yml) so this image can
# include ml/ as a sibling of backend/ — inference imports it the same way
# it's imported in local dev (see app/ml/inference.py, docs/architecture.md).
FROM python:3.12-slim

WORKDIR /app

COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend/app backend/app
COPY backend/alembic backend/alembic
COPY backend/alembic.ini backend/alembic.ini
COPY ml ml

# Trained model artifacts (ml/models/*.joblib) are gitignored — regenerated
# here at build time so `docker compose up --build` works on a fresh clone
# without a manual `make train` step first. Training and inference are
# still separate processes (spec section 11): this happens once at image
# build, never at request time.
RUN python ml/training/train_random_forest.py && python ml/training/train_isolation_forest.py

# ml_models_dir's default in app/core/config.py resolves via parents[3] of
# this file's own path, which lands on /app both here and in local dev —
# no override needed as long as that path depth stays in sync with the
# WORKDIR below.
WORKDIR /app/backend

CMD alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000
