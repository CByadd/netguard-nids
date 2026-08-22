import csv
import logging
from collections.abc import Iterator
from pathlib import Path

from collector.parsers.base import DatasetAdapter
from collector.parsers.cic_ids import CicIdsAdapter
from collector.parsers.unsw_nb15 import UnswNb15Adapter
from collector.schema import NormalizedFlow

logger = logging.getLogger(__name__)

ADAPTERS: dict[str, type[DatasetAdapter]] = {
    "cic-ids": CicIdsAdapter,
    "unsw-nb15": UnswNb15Adapter,
}


def read_dataset(path: Path, dataset_format: str) -> Iterator[NormalizedFlow]:
    """Stream a dataset CSV through the adapter for `dataset_format`,
    yielding normalized flows and silently skipping rows that fail
    validation (the adapter already logs why)."""
    adapter_cls = ADAPTERS.get(dataset_format)
    if adapter_cls is None:
        raise ValueError(
            f"Unknown dataset format '{dataset_format}'. Supported: {sorted(ADAPTERS)}"
        )
    adapter = adapter_cls()

    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        reader.fieldnames = [name.strip() for name in reader.fieldnames or []]
        for row in reader:
            flow = adapter.parse_row(row)
            if flow is not None:
                yield flow
