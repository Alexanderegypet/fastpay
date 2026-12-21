"""وقت موحد لكل البوت - التخزين دايمًا UTC نصي (ISO) عشان يشتغل على SQLite و PostgreSQL."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

ISO_FORMAT = "%Y-%m-%dT%H:%M:%S"


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def to_iso(value: datetime | None = None) -> str:
    moment = value or now_utc()
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc).strftime(ISO_FORMAT)


def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.strptime(value[:19], ISO_FORMAT).replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def iso_after(**kwargs: int) -> str:
    return to_iso(now_utc() + timedelta(**kwargs))


def start_of_day_iso() -> str:
    now = now_utc()
    return to_iso(now.replace(hour=0, minute=0, second=0, microsecond=0))


def start_of_month_iso() -> str:
    now = now_utc()
    return to_iso(now.replace(day=1, hour=0, minute=0, second=0, microsecond=0))


def days_ago_iso(days: int) -> str:
    return to_iso(now_utc() - timedelta(days=days))
