from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from tzfpy import get_tz


def timezone_at(lat: float, lon: float) -> str:
    return get_tz(lon, lat)


def local_to_utc(local: datetime, lat: float, lon: float) -> datetime:
    return local.replace(tzinfo=ZoneInfo(timezone_at(lat, lon))).astimezone(UTC)
