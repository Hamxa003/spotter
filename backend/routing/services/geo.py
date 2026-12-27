import math
from bisect import bisect_right
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import accumulate, pairwise

EARTH_RADIUS_MILES = 3958.8
METERS_PER_MILE = 1609.344

Point = tuple[float, float]
"""Longitude then latitude, as in GeoJSON."""


@dataclass(frozen=True)
class RouteLine:
    points: list[Point]
    miles: list[float]
    seconds: list[float]

    @property
    def distance_miles(self) -> float:
        return self.miles[-1]

    @property
    def duration_s(self) -> float:
        return self.seconds[-1]

    def at_mile(self, mile: float) -> tuple[Point, float]:
        """Position and seconds from departure at a distance along the line."""
        index = min(max(bisect_right(self.miles, mile), 1), len(self.miles) - 1)
        start, end = self.miles[index - 1], self.miles[index]
        share = 0.0 if end == start else min(max((mile - start) / (end - start), 0), 1)
        point = _blend(self.points[index - 1], self.points[index], share)
        before, after = self.seconds[index - 1], self.seconds[index]
        return point, before + (after - before) * share


def build_route_line(
    points: Sequence[Point],
    segment_seconds: Sequence[float],
    distance_miles: float,
) -> RouteLine:
    """Vertex distances are scaled so the total matches the provider's distance."""
    if len(segment_seconds) != len(points) - 1:
        raise ValueError("Each segment of the line needs a travel time")
    lengths = segment_miles(points)
    scale = distance_miles / sum(lengths)
    return RouteLine(
        points=list(points),
        miles=list(accumulate((length * scale for length in lengths), initial=0.0)),
        seconds=list(accumulate(segment_seconds, initial=0.0)),
    )


def haversine_miles(a: Point, b: Point) -> float:
    lon1, lat1, lon2, lat2 = map(math.radians, (*a, *b))
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return 2 * EARTH_RADIUS_MILES * math.asin(math.sqrt(h))


def segment_miles(points: Sequence[Point]) -> list[float]:
    return [haversine_miles(a, b) for a, b in pairwise(points)]


def decode_polyline(encoded: str, precision: int = 6) -> list[Point]:
    factor = 10**precision
    values = []
    value = shift = 0
    for character in encoded:
        chunk = ord(character) - 63
        value |= (chunk & 0x1F) << shift
        shift += 5
        if chunk < 0x20:
            values.append(~(value >> 1) if value & 1 else value >> 1)
            value = shift = 0

    latitudes = accumulate(values[0::2])
    longitudes = accumulate(values[1::2])
    return [
        (lon / factor, lat / factor)
        for lat, lon in zip(latitudes, longitudes, strict=True)
    ]


def offset_from_midpoint(start: Point, end: Point, miles: float) -> Point:
    """A point beside the straight line between two places.

    Positive distances are to the left of the direction of travel.
    """
    middle = _blend(start, end, 0.5)
    lon, lat = map(math.radians, middle)
    bearing = _bearing(middle, end) - math.pi / 2
    angle = miles / EARTH_RADIUS_MILES

    new_lat = math.asin(
        math.sin(lat) * math.cos(angle)
        + math.cos(lat) * math.sin(angle) * math.cos(bearing)
    )
    new_lon = lon + math.atan2(
        math.sin(bearing) * math.sin(angle) * math.cos(lat),
        math.cos(angle) - math.sin(lat) * math.sin(new_lat),
    )
    return math.degrees(new_lon), math.degrees(new_lat)


def shared_fraction(
    line: RouteLine, other: RouteLine, tolerance_miles: float = 0.5
) -> float:
    """How much of a line runs along another one, from 0 to 1."""
    cell_degrees = 0.03

    def cell(point: Point) -> tuple[int, int]:
        return int(point[0] // cell_degrees), int(point[1] // cell_degrees)

    nearby: dict[tuple[int, int], list[Point]] = {}
    for point in _resample(other, tolerance_miles / 2):
        nearby.setdefault(cell(point), []).append(point)

    def is_shared(point: Point) -> bool:
        column, row = cell(point)
        return any(
            haversine_miles(point, candidate) <= tolerance_miles
            for dx in (-1, 0, 1)
            for dy in (-1, 0, 1)
            for candidate in nearby.get((column + dx, row + dy), ())
        )

    samples = _resample(line, 1.0)
    return sum(map(is_shared, samples)) / len(samples)


def _resample(line: RouteLine, step_miles: float) -> list[Point]:
    count = max(math.ceil(line.distance_miles / step_miles), 1)
    return [
        line.at_mile(line.distance_miles * index / count)[0]
        for index in range(count + 1)
    ]


def _bearing(start: Point, end: Point) -> float:
    lon1, lat1, lon2, lat2 = map(math.radians, (*start, *end))
    return math.atan2(
        math.sin(lon2 - lon1) * math.cos(lat2),
        math.cos(lat1) * math.sin(lat2)
        - math.sin(lat1) * math.cos(lat2) * math.cos(lon2 - lon1),
    )


def _blend(a: Point, b: Point, share: float) -> Point:
    return a[0] + (b[0] - a[0]) * share, a[1] + (b[1] - a[1]) * share
