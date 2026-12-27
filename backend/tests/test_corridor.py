from datetime import UTC, datetime, timedelta

import pytest

from routing.services.corridor import MAX_POINTS, build_heatmap, corridor_points
from routing.services.geo import haversine_miles
from tests.builders import FakeWeather

NOW = datetime(2027, 1, 5, 12, tzinfo=UTC)
SHORT = [(-97.0, 32.8), (-84.4, 33.7)]
COAST_TO_COAST = [
    [(-118.2, 34.1), (-105.0, 39.7), (-74.0, 40.7)],
    [(-118.2, 34.1), (-97.5, 35.5), (-74.0, 40.7)],
    [(-118.2, 34.1), (-97.0, 32.8), (-74.0, 40.7)],
]


@pytest.mark.parametrize("routes", [[SHORT], COAST_TO_COAST])
def test_point_count_stays_within_the_limit(routes):
    points = corridor_points(routes)

    assert 0 < len(points) <= MAX_POINTS
    assert len(set(points)) == len(points)


def test_points_lie_along_the_route():
    route = [(-100.0, 40.0), (-99.0, 40.0)]

    points = corridor_points([route])

    for lon, lat in points:
        nearest = (min(max(lon, -100.0), -99.0), 40.0)
        assert haversine_miles((lon, lat), nearest) <= 31


def test_every_point_has_49_hours_starting_at_departure():
    departure = NOW + timedelta(hours=2)
    weather = FakeWeather(NOW, wind_speed_10m=lambda hour: float(hour))

    heatmap = build_heatmap([SHORT], departure, NOW, weather)

    assert len(heatmap.wind) == len(heatmap.points)
    assert len(heatmap.wind[0]) == len(heatmap.rain[0]) == len(heatmap.snow[0]) == 49
    assert heatmap.wind[0][0] == 14
    assert heatmap.wind[0][48] == 62


def test_missing_hours_are_empty_rather_than_calm():
    weather = FakeWeather(NOW, rain=lambda hour: None if hour == 20 else 0.0)

    heatmap = build_heatmap([SHORT], NOW, NOW, weather)

    assert heatmap.rain[0][8] is None
    assert heatmap.wind[0][8] is None
    assert heatmap.rain[0][9] == 0


def test_hours_past_the_forecast_are_empty():
    departure = datetime(2027, 1, 20, 12, tzinfo=UTC)

    heatmap = build_heatmap([SHORT], departure, NOW, FakeWeather(NOW))

    assert heatmap.wind[0][0] == 0
    assert heatmap.wind[0][48] is None
