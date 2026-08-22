"""Ingest a dataset CSV into the network_flows table.

Usage:
    python scripts/ingest_dataset.py path/to/file.csv --format cic-ids

Run from the repo root with the backend dependencies installed
(`pip install -r backend/requirements.txt`), since this script uses both
the collector's dataset adapters and the backend's DB session/models.
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from collector.collectors.dataset_collector import ADAPTERS, read_dataset  # noqa: E402

from app.database.session import SessionLocal  # noqa: E402
from app.models import NetworkFlow  # noqa: E402
from app.models.enums import TrafficSource  # noqa: E402

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def ingest(path: Path, dataset_format: str, batch_size: int = 500) -> tuple[int, int]:
    parsed = 0
    db = SessionLocal()
    try:
        batch = []
        for flow in read_dataset(path, dataset_format):
            batch.append(
                NetworkFlow(
                    timestamp=flow.timestamp,
                    source_ip=flow.source_ip,
                    destination_ip=flow.destination_ip,
                    source_port=flow.source_port,
                    destination_port=flow.destination_port,
                    protocol=flow.protocol,
                    packet_count=flow.packet_count,
                    byte_count=flow.byte_count,
                    duration=flow.duration,
                    connection_state=flow.connection_state,
                    source=TrafficSource.DATASET,
                )
            )
            parsed += 1
            if len(batch) >= batch_size:
                db.add_all(batch)
                db.commit()
                batch = []
        if batch:
            db.add_all(batch)
            db.commit()
    finally:
        db.close()
    return parsed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", type=Path)
    parser.add_argument("--format", required=True, choices=sorted(ADAPTERS))
    args = parser.parse_args()

    parsed = ingest(args.csv_path, args.format)
    logger.info("Ingested %d flows from %s (format=%s)", parsed, args.csv_path, args.format)


if __name__ == "__main__":
    main()
