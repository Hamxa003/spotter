from dataclasses import dataclass
from datetime import datetime, timedelta
from itertools import pairwise

from routing.services.geo import RouteLine


@dataclass(frozen=True)
class Checkpoint:
    mile: float
    lon: float
    lat: float
    eta_utc: datetime
    covered_miles: float


def sample_checkpoints(
    line: RouteLine, departure_utc: datetime, interval_miles: float
) -> list[Checkpoint]:
    marks = _marks(line.distance_miles, interval_miles)
    # Each checkpoint stands for the road halfway to its neighbours.
    edges = [marks[0], *((a + b) / 2 for a, b in pairwise(marks)), marks[-1]]

    checkpoints = []
    for mark, (start, end) in zip(marks, pairwise(edges), strict=True):
        (lon, lat), seconds = line.at_mile(mark)
        eta = departure_utc + timedelta(seconds=seconds)
        checkpoints.append(Checkpoint(mark, lon, lat, eta, end - start))
    return checkpoints


def _marks(distance_miles: float, interval_miles: float) -> list[float]:
    marks = [0.0]
    # The margin avoids a second checkpoint on top of the destination.
    while marks[-1] + interval_miles < distance_miles - 0.01:
        marks.append(marks[-1] + interval_miles)
    return [*marks, distance_miles]
