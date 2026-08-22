"""Seeds the database with realistic demo data for local development, so
the dashboard isn't empty on a fresh `docker compose up`.

Runs the same simulator scenarios (and the same detection pipeline) the
"Demo Mode" panel in the UI uses — this is not separate fake data, it's the
real pipeline's output.

Usage: python scripts/seed_dev_data.py
Requires the database to be migrated (`alembic upgrade head`) and
reachable via DATABASE_URL; run with the backend's dependencies installed.
"""

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from app.database.session import SessionLocal  # noqa: E402
from app.services.detection_pipeline import process_window  # noqa: E402
from app.services.simulator import generate_scenario  # noqa: E402

# (scenario, minutes_ago, seed) — spread over the last hour so the
# dashboard's recent-activity views have something to show at different times.
SCENARIOS = [
    ("port_scan", 5, 1),
    ("connection_flood", 15, 2),
    ("repeated_failed_connections", 30, 3),
    ("traffic_anomaly", 45, 4),
    ("normal", 50, 5),
    ("normal", 55, 6),
]


def main() -> None:
    now = datetime.now(timezone.utc)
    db = SessionLocal()
    try:
        for scenario, minutes_ago, seed in SCENARIOS:
            source_ip, flows = generate_scenario(scenario, seed=seed)
            observed_at = now - timedelta(minutes=minutes_ago)
            incident = process_window(
                db, source_ip, flows, window_seconds=2.0, observed_at=observed_at
            )
            result = incident.incident_number if incident else "no incident (normal traffic)"
            print(f"{scenario} ({source_ip}): {result}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
