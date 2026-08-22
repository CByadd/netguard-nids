from datetime import datetime

from sqlalchemy import DateTime
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    # Every Mapped[datetime] column gets a timezone-aware TIMESTAMP.
    # Without this, tz-aware Python datetimes silently become naive on
    # round-trip (both SQLite and plain Postgres TIMESTAMP), which breaks
    # any comparison between "just loaded from DB" and "just created" values.
    type_annotation_map = {datetime: DateTime(timezone=True)}
