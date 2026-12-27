import httpx

from routing.clients.base import (
    NoRouteError,
    ProviderUnavailableError,
    Throttle,
    request_json,
)
from routing.services.geo import (
    METERS_PER_MILE,
    Point,
    RouteLine,
    build_route_line,
    decode_polyline,
)

NO_ROUTE_CODES = {"NoRoute", "NoSegment"}
# OSRM moves a stop to the nearest road however far away that is.
MAX_SNAP_METERS = 50_000


class OsrmClient:
    name = "osrm"

    def __init__(self, base_url: str, http: httpx.Client, throttle: Throttle):
        self.base_url = base_url.rstrip("/")
        self.http = http
        self.throttle = throttle

    def routes(self, stops: list[Point]) -> list[RouteLine]:
        """The main route first, with alternatives when there are no waypoints."""
        path = ";".join(f"{lon:.6f},{lat:.6f}" for lon, lat in stops)
        params = {
            "overview": "full",
            "geometries": "polyline6",
            "annotations": "duration",
            "continue_straight": "true",
        }
        if len(stops) == 2:
            params["alternatives"] = "3"

        status, body = request_json(
            self.http,
            "GET",
            f"{self.base_url}/route/v1/driving/{path}",
            throttle=self.throttle,
            params=params,
        )
        if status != 200:
            if body.get("code") in NO_ROUTE_CODES:
                raise NoRouteError(body.get("message"))
            raise ProviderUnavailableError(body.get("message"))

        ends = (body["waypoints"][0], body["waypoints"][-1])
        if any(end["distance"] > MAX_SNAP_METERS for end in ends):
            raise NoRouteError("A place is too far from any road")

        return [_parse_route(route) for route in body["routes"]]


def _parse_route(route: dict) -> RouteLine:
    seconds: list[float] = []
    for leg in route["legs"]:
        durations = leg["annotation"]["duration"]
        # Segment times leave out turn delays, so stretch them to the leg total.
        scale = leg["duration"] / sum(durations)
        seconds.extend(duration * scale for duration in durations)
    return build_route_line(
        decode_polyline(route["geometry"]),
        seconds,
        route["distance"] / METERS_PER_MILE,
    )
