from abc import ABC, abstractmethod

from collector.schema import NormalizedFlow


class DatasetAdapter(ABC):
    """Maps one dataset's raw CSV row format to the normalized flow schema.

    Adapters must not raise on a single bad row — return None so the
    ingestion pipeline can skip it and keep a count, rather than aborting
    an entire file over one malformed line.
    """

    @abstractmethod
    def parse_row(self, row: dict[str, str]) -> NormalizedFlow | None: ...
