# Database

PostgreSQL via SQLAlchemy 2.0 models (`backend/app/models/`), Alembic migrations (`backend/alembic/`).

## Entities

| Table | Purpose |
|---|---|
| `devices` | Known devices seen on the network |
| `network_flows` | Normalized flow records — from dataset ingestion, simulation, or live capture |
| `traffic_features` | Extracted features per flow (see `app/services/feature_extraction.py`) |
| `detection_events` | Individual rule/ML detections, each with an `evidence` JSON list |
| `incidents` | Correlated, investigator-facing security incidents |
| `incident_evidence` | Links detection events to the incident(s) they support |
| `model_predictions` | Raw ML output — kept separate from `detection_events` so a prediction is never conflated with a confirmed detection |

`network_flows.source` (`TrafficSource` enum: `dataset` / `simulated` / `live`) is what enforces spec section 7's requirement that dataset and simulated traffic are never presented as live telemetry — every query and dashboard view can filter or label by this field.

## Migrations

```bash
cd backend
alembic upgrade head       # apply
alembic downgrade base     # roll back everything
```

One non-obvious fix baked into the initial migration: Alembic's autogenerate does not emit `DROP TYPE` for Postgres `ENUM` columns in the `downgrade()` it generates. Without an explicit fix, `downgrade base` followed by `upgrade head` fails with `type "..." already exists`. The initial migration (`backend/alembic/versions/99fdd75b340e_initial_schema.py`) drops all 6 enum types explicitly at the end of `downgrade()` — verified with a real up/down/up cycle against Postgres.

## Local model tests without Postgres

`backend/tests/test_models.py` round-trips models through an in-memory SQLite engine. This works because every enum column uses SQLAlchemy's generic `Enum` type (native `ENUM` on Postgres, `VARCHAR` + `CHECK` on SQLite) rather than a Postgres-only type — keeps the fast test suite runnable without a database.
