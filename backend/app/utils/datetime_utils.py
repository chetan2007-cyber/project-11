from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def to_user_timezone(dt: datetime, tz_name: str) -> datetime:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    try:
        tz = ZoneInfo(tz_name)
    except Exception:
        tz = timezone.utc
    return dt.astimezone(tz)


def user_local_date(tz_name: str) -> date:
    return to_user_timezone(utc_now(), tz_name).date()


def combine_local_to_utc(target_date: date, local_time: time, tz_name: str) -> datetime:
    try:
        tz = ZoneInfo(tz_name)
    except Exception:
        tz = timezone.utc
    local_dt = datetime.combine(target_date, local_time, tzinfo=tz)
    return local_dt.astimezone(timezone.utc)


def week_bounds_utc(reference_date: date, tz_name: str) -> tuple[datetime, datetime]:
    """Return Monday 00:00 and Sunday 23:59:59 in user's timezone converted to UTC."""
    monday = reference_date - timedelta(days=reference_date.weekday())
    sunday = monday + timedelta(days=6)
    start_utc = combine_local_to_utc(monday, time.min, tz_name)
    end_utc = combine_local_to_utc(sunday, time(23, 59, 59), tz_name)
    return start_utc, end_utc
