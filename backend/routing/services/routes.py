from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from routing.clients.base import (
    DistanceLimitError,
    NoRouteError,
    ProviderUnavailableError,
)
from routing.services.geo import (
    Point,
    RouteLine,
    offset_from_midpoint,
    shared_fraction,
)

ROUTE_COUNT = 3
DETOUR_OFFSETS = (0.12, -0.12, 0.20, -0.20)
MAX_DURATION_RATIO = 1.5
MAX_SHARED_FRACTION = 0.8

CAR_PROFILE_NOTICE = (
    "Truck routing was not available for this trip, "
    "so these routes use car roads and driving times."
)


class Provider(Protocol):
    name: str

    def routes(self, stops: list[Point]) -> list[RouteLine]: ...


@dataclass(frozen=True)
class Selection:
    provider: str
    routes: list[RouteLine]
    notices: list[str]


def select_routes(
    origin: Point, destination: Point, providers: Sequence[Provider]
) -> Selection:
    """Routes all come from one provider, because their speeds are not comparable."""
    *preferred, last = providers
    for provider in preferred:
        try:
            return _select(provider, origin, destination)
        except (DistanceLimitError, ProviderUnavailableError):
            continue
    return _select(last, origin, destination, keep_partial=True)


def _select(
    provider: Provider,
    origin: Point,
    destination: Point,
    keep_partial: bool = False,
) -> Selection:
    candidates = provider.routes([origin, destination])
    max_duration = MAX_DURATION_RATIO * min(line.duration_s for line in candidates)
    kept: list[RouteLine] = []

    def consider(line: RouteLine) -> None:
        if len(kept) < ROUTE_COUNT and _is_worth_keeping(line, kept, max_duration):
            kept.append(line)

    for line in candidates:
        consider(line)

    trip_miles = candidates[0].distance_miles
    for offset in DETOUR_OFFSETS:
        if len(kept) == ROUTE_COUNT:
            break
        waypoint = offset_from_midpoint(origin, destination, offset * trip_miles)
        try:
            consider(provider.routes([origin, waypoint, destination])[0])
        except NoRouteError:
            continue
        except ProviderUnavailableError:
            if not keep_partial:
                raise
            break

    return Selection(provider.name, kept, _notices(provider.name, len(kept)))


def _is_worth_keeping(
    line: RouteLine, kept: list[RouteLine], max_duration: float
) -> bool:
    if line.duration_s > max_duration:
        return False
    return all(shared_fraction(line, other) <= MAX_SHARED_FRACTION for other in kept)


def _notices(provider: str, count: int) -> list[str]:
    notices = []
    if provider == "osrm":
        notices.append(CAR_PROFILE_NOTICE)
    if count < ROUTE_COUNT:
        found = "1 route" if count == 1 else f"{count} routes"
        notices.append(f"Only {found} could be found for this trip.")
    return notices
