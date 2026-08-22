import logging
from datetime import datetime, timezone

from pydantic import ValidationError

from collector.parsers.base import DatasetAdapter
from collector.schema import NormalizedFlow

logger = logging.getLogger(__name__)


class UnswNb15Adapter(DatasetAdapter):
    """Adapter for the UNSW-NB15 flow CSV columns (srcip, sport, dstip,
    dsport, proto, state, dur, sbytes, dbytes, Spkts, Dpkts, Stime, ...)."""

    def parse_row(self, row: dict[str, str]) -> NormalizedFlow | None:
        try:
            timestamp = datetime.fromtimestamp(int(row["Stime"]), tz=timezone.utc)

            return NormalizedFlow(
                timestamp=timestamp,
                source_ip=row["srcip"].strip(),
                destination_ip=row["dstip"].strip(),
                source_port=int(row["sport"]),
                destination_port=int(row["dsport"]),
                protocol=row["proto"].strip().upper(),
                packet_count=int(row["Spkts"]) + int(row["Dpkts"]),
                byte_count=int(row["sbytes"]) + int(row["dbytes"]),
                duration=float(row["dur"]),
                connection_state=row.get("state", "").strip() or None,
                label=row.get("attack_cat", "").strip() or None,
            )
        except (KeyError, ValueError, ValidationError) as exc:
            logger.warning("Skipping malformed UNSW-NB15 row: %s", exc)
            return None
