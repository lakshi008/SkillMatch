from __future__ import annotations

from datetime import UTC, datetime

from dateutil import parser as dtparser


def parse_dt(value: object) -> datetime | None:
    """Parse ISO strings or unix epochs into aware UTC datetimes. Returns None on failure."""
    if value in (None, "", 0):
        return None
    try:
        if isinstance(value, int | float):
            return datetime.fromtimestamp(float(value), tz=UTC)
        s = str(value).strip()
        if s.isdigit():
            return datetime.fromtimestamp(float(s), tz=UTC)
        dt = dtparser.parse(s)
        return dt if dt.tzinfo else dt.replace(tzinfo=UTC)
    except (ValueError, OverflowError, TypeError):
        return None


def positive_or_none(value: object) -> float | None:
    try:
        v = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return v if v > 0 else None
