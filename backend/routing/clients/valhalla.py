import httpx

from routing.clients.base import (
    DistanceLimitError,
    NoRouteError,
    Throttle,
    request_json,
)
from routing.services.geo import (
    Point,
    RouteLine,
    build_route_line,
    decode_polyline,
    segment_miles,
)

DISTANCE_LIMIT_CODE = 154


class ValhallaClient:
    name = "valhalla"

    def __init__(self, base_url: str, http: httpx.Client, throttle: Throttle):
        self.base_url = base_url.rstrip("/")
        self.http = http
        self.throttle = throttle

    def routes(self, stops: list[Point]) -> list[RouteLine]:
        """The main route first, with alternatives when there are no waypoints."""
        locations = [{"lon": lon, "lat": lat} for lon, lat in stops]
        for waypoint in locations[1:-1]:
            waypoint["type"] = "through"
        payload = {"locations": locations, "costing": "truck", "units": "miles"}
        if len(stops) == 2:
            payload["alternates"] = 2

        status, body = request_json(
            self.http,
            "POST",
            f"{self.base_url}/route",
            throttle=self.throttle,
            json=payload,
        )
        if status != 200:
            if body.get("error_code") == DISTANCE_LIMIT_CODE:
                raise DistanceLimitError(body.get("error"))
            raise NoRouteError(body.get("error"))

        trips = [body, *body.get("alternates", [])]
        return [_parse_trip(item["trip"]) for item in trips]


def _parse_trip(trip: dict) -> RouteLine:
    points: list[Point] = []
    seconds: list[float] = []
    for leg in trip["legs"]:
        shape = decode_polyline(leg["shape"])
        seconds.extend(_segment_seconds(shape, leg["maneuvers"]))
        # Consecutive legs share the point where they meet.
        points.extend(shape[1:] if points else shape)
    return build_route_line(points, seconds, trip["summary"]["length"])


def _segment_seconds(shape: list[Point], maneuvers: list[dict]) -> list[float]:
    lengths = segment_miles(shape)
    seconds = [0.0] * len(lengths)
    for maneuver in maneuvers:
        span = range(maneuver["begin_shape_index"], maneuver["end_shape_index"])
        total = sum(lengths[index] for index in span)
        for index in span:
            share = lengths[index] / total if total else 1 / len(span)
            seconds[index] = maneuver["time"] * share
    return seconds
