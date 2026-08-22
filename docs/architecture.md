# Architecture

## Pipeline

```
Network Traffic / Dataset
          |
          v
   Traffic Collector
          |
          v
   Flow Normalization
          |
          v
   Feature Extraction
          |
          +--------------------+
          |                    |
          v                    v
   Rule Detection       ML Detection
          |                    |
          +---------+----------+
                    |
                    v
             Event Correlation
                    |
                    v
             Deduction Engine
                    |
                    v
              Risk Scoring
                    |
                    v
            Incident Management
                    |
             +------+------+
             |             |
             v             v
         REST API       WebSocket
             |             |
             +------+------+
                    |
                    v
             Security Dashboard
```

## Component boundaries

- `backend/app/detection` — rule engine + ML inference. Produces `DetectionEvent`s with evidence, never a bare boolean.
- `backend/app/deduction` — combines detection events, historical activity, and correlation into a `Deduction` with an explanation and confidence. No LLM involved — this is deterministic, reproducible logic over structured evidence.
- `backend/app/risk` — turns severity + confidence + correlated evidence into a transparent 0-100 risk score with stored per-factor breakdown.
- `backend/app/services` — orchestration/business logic. API routes call into services; they do not contain logic themselves.
- `backend/app/database`, `backend/app/models` — SQLAlchemy engine/session and ORM models.
- `ml/` — training and evaluation live outside the backend process. The backend loads a versioned, already-trained model; it never trains during request handling.
- `collector/` — dataset ingestion and (later) live packet capture, normalized into the same flow schema the rest of the pipeline consumes.

## Why this split

Detection, deduction, and risk are kept as separate modules (not one "analysis" blob) because each has a distinct, testable contract: detection emits evidence, deduction interprets evidence into a labeled conclusion, risk scores the conclusion. Testing each in isolation is what makes the pipeline's output reproducible and explainable, which is the core requirement of this project.

## Status

Phase 1 (this commit): repo scaffold, Docker Compose (postgres/backend/frontend), FastAPI skeleton with a real DB-backed health check, Vite/React/TS/Tailwind skeleton. No detection, ML, or dashboard logic yet — see `IMPLEMENTATION_PLAN.md` for what's next.
