import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from itertools import count, pairwise

from routing.services.geo import Point, haversine_miles
from routing.services.weather import (
    Forecast,
    WeatherClient,
    WeatherUnavailableError,
    fetch_forecasts,
    forecast_horizon,
    snap,
)

HOURS = range(49)
MAX_POINTS = 300
CORRIDOR_MILES = 30
FIRST_STEP_TENTHS = 2
SAMPLE_MILES = 5
MILES_PER_DEGREE = 69.17

Series = list[float | None]


@dataclass(frozen=True)
class Heatmap:
    points: list[Point]
    wind: list[Series]
    rain: list[Series]
    snow: list[Series]


def corridor_points(
    routes: Sequence[Sequence[Point]], max_points: int = MAX_POINTS
) -> list[Point]:
    """Grid points near any route, on the finest grid that stays within the limit."""
    samples = [sample for route in routes for sample in _densify(route)]
    # Whole tenths of a degree, so points can share the cache used for checkpoints.
    for tenths in count(FIRST_STEP_TENTHS):
        step = tenths / 10
        points = _grid_near(samples, step)
        if len(points) <= max_points:
            return points


def build_heatmap(
    routes: Sequence[Sequence[Point]],
    departure_utc: datetime,
    now: datetime,
    client: WeatherClient,
) -> Heatmap:
    points = corridor_points(routes)
    locations = [(lat, lon) for lon, lat in points]
    last_hour = departure_utc + timedelta(hours=HOURS[-1])
    # Hours past the end of the forecast are left empty, but departure must be in it.
    last_moment = max(departure_utc, min(last_hour, forecast_horizon(now)))
    forecasts = fetch_forecasts(locations, last_moment, now, client)

    series = [_hourly(forecasts[location], departure_utc) for location in locations]
    return Heatmap(
        points=points,
        wind=[wind for wind, _, _ in series],
        rain=[rain for _, rain, _ in series],
        snow=[snow for _, _, snow in series],
    )


def _hourly(forecast: Forecast, departure_utc: datetime) -> tuple[Series, ...]:
    """A missing hour stays empty, so that it is never shown as calm weather."""
    wind, rain, snow = [], [], []
    for hour in HOURS:
        try:
            conditions = forecast.at(departure_utc + timedelta(hours=hour))
        except WeatherUnavailableError:
            values = None, None, None
        else:
            values = (
                round(conditions.wind_mph, 1),
                round(conditions.rain_in_hr, 3),
                round(conditions.snow_in_hr, 3),
            )
        for series, value in zip((wind, rain, snow), values, strict=True):
            series.append(value)
    return wind, rain, snow


def _densify(route: Sequence[Point]) -> list[Point]:
    samples = [route[0]]
    for (lon1, lat1), (lon2, lat2) in pairwise(route):
        miles = haversine_miles((lon1, lat1), (lon2, lat2))
        steps = max(math.ceil(miles / SAMPLE_MILES), 1)
        samples.extend(
            (
                lon1 + (lon2 - lon1) * index / steps,
                lat1 + (lat2 - lat1) * index / steps,
            )
            for index in range(1, steps + 1)
        )
    return samples


def _grid_near(samples: Sequence[Point], step: float) -> list[Point]:
    # A coarse grid needs a wider reach, or stretches of road would have no point.
    reach = max(CORRIDOR_MILES, 0.75 * step * MILES_PER_DEGREE)
    lat_reach = reach / MILES_PER_DEGREE
    cells = set()
    for lon, lat in samples:
        shrink = math.cos(math.radians(lat))
        lon_reach = lat_reach / shrink
        for row in _cells(lat, lat_reach, step):
            for column in _cells(lon, lon_reach, step):
                north = row * step - lat
                east = (column * step - lon) * shrink
                if math.hypot(north, east) <= lat_reach:
                    cells.add((column, row))
    return [
        (snap(column * step, step), snap(row * step, step))
        for column, row in sorted(cells)
    ]


def _cells(value: float, reach: float, step: float) -> range:
    return range(
        math.ceil((value - reach) / step), math.floor((value + reach) / step) + 1
    )
