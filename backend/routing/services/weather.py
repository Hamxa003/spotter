import math
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from itertools import batched
from typing import Protocol

from django.core.cache import cache

BATCH_SIZE = 50
GRID_STEP_DEGREES = 0.1
# The free weather service limits how many locations can be asked for per minute.
MAX_LOCATIONS = 500
PARALLEL_BATCHES = 4
CACHE_SECONDS = 30 * 60
MAX_FORECAST_DAYS = 16
HOUR = timedelta(hours=1)

Location = tuple[float, float]
"""Latitude and longitude snapped to the weather grid."""


class WeatherUnavailableError(Exception):
    pass


class BeyondForecastError(Exception):
    pass


class WeatherClient(Protocol):
    def hourly(self, locations: list[Location], forecast_days: int) -> list[dict]: ...


@dataclass(frozen=True)
class Conditions:
    wind_mph: float
    gust_mph: float
    rain_in_hr: float
    snow_in_hr: float


@dataclass(frozen=True)
class Forecast:
    start: datetime
    wind: list[float | None]
    gust: list[float | None]
    rain: list[float | None]
    showers: list[float | None]
    snow: list[float | None]

    @property
    def end(self) -> datetime:
        return self.start + HOUR * (len(self.wind) - 1)

    def at(self, moment: datetime) -> Conditions:
        hours = (moment - self.start) / HOUR
        before, after = math.floor(hours), math.ceil(hours)
        if before < 0 or after >= len(self.wind):
            raise WeatherUnavailableError("The forecast does not cover this time")

        # Wind speed is measured on the hour. Gusts, rain and snow describe
        # the hour that ends at the timestamp.
        needed = (
            self.wind[before],
            self.wind[after],
            self.gust[after],
            self.rain[after],
            self.showers[after],
            self.snow[after],
        )
        if any(value is None for value in needed):
            raise WeatherUnavailableError("The forecast has missing values")

        wind_before, wind_after, gust, rain, showers, snow = needed
        wind = wind_before + (wind_after - wind_before) * (hours - before)
        # Rounding removes float noise that could move a sum across a threshold.
        return Conditions(wind, gust, round(rain + showers, 4), snow)


def grid_locations(points: Sequence[tuple[float, float]]) -> list[Location]:
    """One location per (latitude, longitude), on a coarser grid for long trips."""
    step = GRID_STEP_DEGREES
    while True:
        locations = [(snap(lat, step), snap(lon, step)) for lat, lon in points]
        if len(set(locations)) <= MAX_LOCATIONS:
            return locations
        step += GRID_STEP_DEGREES


def forecast_horizon(now: datetime) -> datetime:
    return _start_of_day(now) + timedelta(days=MAX_FORECAST_DAYS) - HOUR


def forecast_days_needed(last_moment: datetime, now: datetime) -> int:
    if last_moment > forecast_horizon(now):
        raise BeyondForecastError(
            f"The trip ends after the {MAX_FORECAST_DAYS} day weather forecast. "
            "Choose an earlier departure."
        )
    return (_next_hour(last_moment) - _start_of_day(now)).days + 1


def fetch_forecasts(
    locations: Sequence[Location],
    last_moment: datetime,
    now: datetime,
    client: WeatherClient,
) -> dict[Location, Forecast]:
    forecast_days = forecast_days_needed(last_moment, now)
    forecasts = {}
    missing = []
    for location in dict.fromkeys(locations):
        cached = cache.get(_cache_key(location))
        if cached and cached.end >= _next_hour(last_moment):
            forecasts[location] = cached
        else:
            missing.append(location)

    def fetch(batch: tuple[Location, ...]) -> dict[Location, Forecast]:
        series = client.hourly(list(batch), forecast_days)
        fetched = dict(zip(batch, map(_parse, series), strict=True))
        # Stored per batch, so a retry after a failure only asks for the rest.
        for location, forecast in fetched.items():
            cache.set(_cache_key(location), forecast, CACHE_SECONDS)
        return fetched

    with ThreadPoolExecutor(PARALLEL_BATCHES) as pool:
        for fetched in pool.map(fetch, batched(missing, BATCH_SIZE, strict=False)):
            forecasts.update(fetched)
    return forecasts


def _parse(hourly: dict) -> Forecast:
    try:
        return Forecast(
            start=datetime.fromisoformat(hourly["time"][0]).replace(tzinfo=UTC),
            wind=hourly["wind_speed_10m"],
            gust=hourly["wind_gusts_10m"],
            rain=hourly["rain"],
            showers=hourly["showers"],
            snow=hourly["snowfall"],
        )
    except (KeyError, IndexError) as error:
        raise WeatherUnavailableError("The forecast is incomplete") from error


def snap(value: float, step: float) -> float:
    return round(round(value / step) * step, 2)


def _start_of_day(moment: datetime) -> datetime:
    return moment.astimezone(UTC).replace(hour=0, minute=0, second=0, microsecond=0)


def _next_hour(moment: datetime) -> datetime:
    floor = moment.replace(minute=0, second=0, microsecond=0)
    return floor if floor == moment else floor + HOUR


def _cache_key(location: Location) -> str:
    return f"weather:{location[0]}:{location[1]}"
