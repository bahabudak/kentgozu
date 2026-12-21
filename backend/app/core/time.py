from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    TR_TZ = ZoneInfo("Europe/Istanbul")
except ZoneInfoNotFoundError:
    TR_TZ = timezone(timedelta(hours=3))


def now_tr() -> datetime:
    """Türkiye yerel saatine (Europe/Istanbul, UTC+3) göre timezone-aware zaman döndürür."""
    return datetime.now(TR_TZ)


def to_tr_tz(dt: datetime | None) -> datetime | None:
    """Datetime nesnesini Europe/Istanbul saat dilimine normalize eder."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=TR_TZ)
    return dt.astimezone(TR_TZ)
