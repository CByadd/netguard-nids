import logging
from datetime import datetime

from pydantic import ValidationError

from collector.parsers.base import DatasetAdapter
from collector.schema import NormalizedFlow

logger = logging.getLogger(__name__)

# CICFlowMeter (CIC-IDS2017 / CSE-CIC-IDS2018) encodes protocol as the IANA
# number. Only the protocols relevant to this project's detections are named;
# anything else keeps its raw numeric string.
_PROTOCOL_NUMBERS = {"6": "TCP", "17": "UDP", "1": "ICMP"}

# CICFlowMeter CSVs are inconsistent about timestamp format across dataset
# releases/files. Try known formats in order, skip the row if none match.
_TIMESTAMP_FORMATS = (
    "%d/%m/%Y %H:%M:%S",
    "%d/%m/%Y %I:%M:%S %p",
    "%Y-%m-%d %H:%M:%S",
)


def _parse_timestamp(raw: str) -> datetime | None:
    for fmt in _TIMESTAMP_FORMATS:
        try:
            return datetime.strptime(raw.strip(), fmt)
        except ValueError:
            continue
    return None


class CicIdsAdapter(DatasetAdapter):
    """Adapter for CIC-IDS2017 / CSE-CIC-IDS2018 CICFlowMeter output.

    Column names in these CSVs commonly have leading spaces (a known dataset
    quirk); callers should read the CSV with stripped header keys.
    """

    def parse_row(self, row: dict[str, str]) -> NormalizedFlow | None:
        try:
            timestamp = _parse_timestamp(row["Timestamp"])
            if timestamp is None:
                logger.warning("Unparseable timestamp, skipping row: %r", row.get("Timestamp"))
                return None

            protocol_raw = row["Protocol"].strip()
            protocol = _PROTOCOL_NUMBERS.get(protocol_raw, protocol_raw)

            fwd_packets = int(float(row["Total Fwd Packets"]))
            bwd_packets = int(float(row["Total Backward Packets"]))
            fwd_bytes = int(float(row["Total Length of Fwd Packets"]))
            bwd_bytes = int(float(row["Total Length of Bwd Packets"]))

            # CICFlowMeter reports Flow Duration in microseconds.
            duration_seconds = float(row["Flow Duration"]) / 1_000_000

            label = row.get("Label")

            return NormalizedFlow(
                timestamp=timestamp,
                source_ip=row["Source IP"].strip(),
                destination_ip=row["Destination IP"].strip(),
                source_port=int(float(row["Source Port"])),
                destination_port=int(float(row["Destination Port"])),
                protocol=protocol,
                packet_count=fwd_packets + bwd_packets,
                byte_count=fwd_bytes + bwd_bytes,
                duration=duration_seconds,
                label=label.strip() if label else None,
            )
        except (KeyError, ValueError, ValidationError) as exc:
            logger.warning("Skipping malformed CIC-IDS row: %s", exc)
            return None
