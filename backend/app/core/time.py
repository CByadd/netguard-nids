from datetime import datetime, timezone


def as_utc(value: datetime) -> datetime:
    """SQLite (unlike Postgres) doesn't actually preserve tzinfo through a
    DateTime(timezone=True) column round-trip, so a value loaded from the
    ORM can come back naive even though it was stored aware. Every
    datetime this app stores is UTC, so a naive value is assumed UTC."""
    return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)
