from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from django.core.cache import caches

from routing.services.checkpoints import Checkpoint, sample_checkpoints
from routing.services.geo import Point, RouteLine
from routing.services.recommend import (
    Summary,
    explain,
    rank,
    summarize,
    travel_advised,
)
from routing.services.risk import Level, Risk, classify
from routing.services.routes import Provider, Selection, select_routes
from routing.services.timezones import timezone_at
from routing.services.weather import (
    Conditions,
    WeatherClient,
    fetch_forecasts,
    grid_locations,
)

ROUTE_CACHE_SECONDS = 60 * 60


@dataclass(frozen=True)
class Trip:
    origin: Point
    destination: Point
    departure_utc: datetime
    load_lb: float
    interval_miles: int


@dataclass(frozen=True)
class AssessedCheckpoint:
    checkpoint: Checkpoint
    timezone: str
    conditions: Conditions
    risk: Risk

    @property
    def level(self) -> Level:
        return self.risk.level

    @property
    def covered_miles(self) -> float:
        return self.checkpoint.covered_miles


@dataclass(frozen=True)
class AssessedRoute:
    id: str
    line: RouteLine
    checkpoints: list[AssessedCheckpoint]
    summary: Summary

    @property
    def duration_s(self) -> float:
        return self.line.duration_s


@dataclass(frozen=True)
class Plan:
    provider: str
    departure_utc: datetime
    routes: list[AssessedRoute]
    travel_advised: bool
    reason: str
    notices: list[str]


def plan_trip(
    trip: Trip,
    providers: Sequence[Provider],
    weather: WeatherClient,
    now: datetime,
) -> Plan:
    selection = _cached_routes(trip, providers)
    sampled = [
        sample_checkpoints(line, trip.departure_utc, trip.interval_miles)
        for line in selection.routes
    ]
    everywhere = [checkpoint for route in sampled for checkpoint in route]
    locations = grid_locations([(c.lat, c.lon) for c in everywhere])
    location_of = dict(zip(everywhere, locations, strict=True))
    forecasts = fetch_forecasts(
        locations,
        max(c.eta_utc for c in everywhere),
        now,
        weather,
    )

    def assess(checkpoint: Checkpoint) -> AssessedCheckpoint:
        forecast = forecasts[location_of[checkpoint]]
        conditions = forecast.at(checkpoint.eta_utc)
        risk = classify(
            conditions.wind_mph,
            conditions.rain_in_hr,
            conditions.snow_in_hr,
            trip.load_lb,
        )
        zone = timezone_at(checkpoint.lat, checkpoint.lon)
        return AssessedCheckpoint(checkpoint, zone, conditions, risk)

    routes = []
    for number, (line, checkpoints) in enumerate(
        zip(selection.routes, sampled, strict=True), start=1
    ):
        assessed = [assess(checkpoint) for checkpoint in checkpoints]
        routes.append(AssessedRoute(f"r{number}", line, assessed, summarize(assessed)))

    ranked = rank(routes)
    return Plan(
        provider=selection.provider,
        departure_utc=trip.departure_utc,
        routes=ranked,
        travel_advised=travel_advised(ranked[0]),
        reason=explain(ranked),
        notices=selection.notices,
    )


def _cached_routes(trip: Trip, providers: Sequence[Provider]) -> Selection:
    """Load and interval do not change the roads, so they are not in the key."""
    ends = (*trip.origin, *trip.destination)
    key = "routes:" + ":".join(f"{value:.5f}" for value in ends)
    selection = caches["routes"].get(key)
    if selection is None:
        selection = select_routes(trip.origin, trip.destination, providers)
        caches["routes"].set(key, selection, ROUTE_CACHE_SECONDS)
    return selection
