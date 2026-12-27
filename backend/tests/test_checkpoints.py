from datetime import UTC, datetime, timedelta
from itertools import pairwise

import pytest

from routing.services.checkpoints import sample_checkpoints
from routing.services.geo import build_route_line
from tests.builders import straight_line

DEPARTURE = datetime(2027, 1, 5, 14, tzinfo=UTC)


def miles(checkpoints):
    return [checkpoint.mile for checkpoint in checkpoints]


def test_exact_spacing_does_not_repeat_the_destination():
    checkpoints = sample_checkpoints(straight_line(100, 2), DEPARTURE, 25)

    assert miles(checkpoints) == pytest.approx([0, 25, 50, 75, 100])
    assert [c.covered_miles for c in checkpoints] == pytest.approx(
        [12.5, 25, 25, 25, 12.5]
    )


def test_short_final_segment():
    checkpoints = sample_checkpoints(straight_line(60, 1), DEPARTURE, 25)

    assert miles(checkpoints) == pytest.approx([0, 25, 50, 60])
    assert [c.covered_miles for c in checkpoints] == pytest.approx([12.5, 25, 17.5, 5])


def test_trip_shorter_than_the_interval():
    checkpoints = sample_checkpoints(straight_line(8, 0.2), DEPARTURE, 50)

    assert miles(checkpoints) == pytest.approx([0, 8])
    assert [c.covered_miles for c in checkpoints] == pytest.approx([4, 4])


@pytest.mark.parametrize("interval", [10, 25, 50])
def test_covered_miles_add_up_to_the_route_distance(interval):
    line = straight_line(823.1, 13.4)

    checkpoints = sample_checkpoints(line, DEPARTURE, interval)

    assert sum(c.covered_miles for c in checkpoints) == pytest.approx(823.1)
    assert all(a.eta_utc < b.eta_utc for a, b in pairwise(checkpoints))


def test_eta_follows_the_time_along_the_route_not_an_average_speed():
    # 50 slow miles taking two hours, then 50 fast miles taking half an hour.
    degrees = straight_line(100, 1).points[1][0] + 100
    points = [(-100, 40), (-100 + degrees / 2, 40), (-100 + degrees, 40)]
    line = build_route_line(points, [7200, 1800], 100)

    checkpoints = sample_checkpoints(line, DEPARTURE, 50)

    assert [c.eta_utc - DEPARTURE for c in checkpoints] == pytest.approx(
        [timedelta(), timedelta(hours=2), timedelta(hours=2.5)],
        abs=timedelta(seconds=1),
    )
