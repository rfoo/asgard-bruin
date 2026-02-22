from __future__ import annotations

from datetime import date, datetime, timedelta

DATE_FORMAT = "%Y-%m-%d"


def parse_run_date(value: str) -> date:
    return datetime.strptime(value, DATE_FORMAT).date()


def to_date_id(value: str | date | datetime) -> int:
    if isinstance(value, str):
        value = parse_run_date(value)
    if isinstance(value, datetime):
        value = value.date()
    return int(value.strftime("%Y%m%d"))


def date_range_inclusive(start: str | date, end: str | date) -> list[date]:
    if isinstance(start, str):
        start = parse_run_date(start)
    if isinstance(end, str):
        end = parse_run_date(end)
    if start > end:
        raise ValueError("start date must be <= end date")
    days = (end - start).days
    return [start + timedelta(days=offset) for offset in range(days + 1)]
