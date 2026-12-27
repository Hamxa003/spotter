import pytest

from routing.services.geo import (
    build_route_line,
    decode_polyline,
    haversine_miles,
    offset_from_midpoint,
    shared_fraction,
)
from tests.builders import straight_line


def test_distance_of_one_degree_of_latitude():
    assert haversine_miles((-100, 40), (-100, 41)) == pytest.approx(69.09, abs=0.01)


def test_decodes_longitude_and_latitude():
    encoded = "_p~iF~ps|U_ulLnnqC_mqNvxq`@"

    assert decode_polyline(encoded, precision=5) == [
        (-120.2, 38.5),
        (-120.95, 40.7),
        (-126.453, 43.252),
    ]


def test_route_line_uses_the_provider_distance_and_segment_times():
    line = build_route_line([(-100, 40), (-100, 41), (-100, 42)], [100, 300], 200)

    assert line.distance_miles == pytest.approx(200)
    assert line.duration_s == 400
    point, seconds = line.at_mile(150)
    assert point == pytest.approx((-100, 41.5), abs=1e-3)
    assert seconds == pytest.approx(250, abs=0.1)


def test_route_line_needs_a_time_for_every_segment():
    with pytest.raises(ValueError):
        build_route_line([(-100, 40), (-100, 41)], [100, 300], 70)


def test_offset_is_measured_from_the_midpoint_to_either_side():
    start, end = (-100, 40), (-90, 40)

    left = offset_from_midpoint(start, end, 50)
    right = offset_from_midpoint(start, end, -50)

    assert left[1] > 40 > right[1]
    assert haversine_miles((-95, 40), left) == pytest.approx(50, abs=0.1)
    assert haversine_miles((-95, 40), right) == pytest.approx(50, abs=0.1)


@pytest.mark.parametrize(
    "other, expected",
    [
        pytest.param(straight_line(100, 2), 1.0, id="same road"),
        pytest.param(straight_line(50, 1), 0.5, id="first half"),
        pytest.param(straight_line(100, 2, lat=40.1), 0.0, id="parallel road"),
    ],
)
def test_shared_fraction(other, expected):
    assert shared_fraction(straight_line(100, 2), other) == pytest.approx(
        expected, abs=0.02
    )
