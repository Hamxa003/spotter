from datetime import UTC, datetime, timedelta

from routing.services.geo import build_route_line
from routing.services.planner import Trip, plan_trip
from tests.builders import FakeProvider, FakeWeather

CHICAGO, DENVER = (-87.62, 41.88), (-104.99, 39.74)


def line(*via):
    points = [CHICAGO, *via, DENVER]
    hours = [7.5 * 3600] * (len(points) - 1)
    return build_route_line(points, hours, 1000)


def provider():
    return FakeProvider("valhalla", [line((-96, 41)), line((-96, 44)), line((-96, 37))])


def plan(departure, weather=None, load_lb=20_000, interval=50, routes=None):
    now = departure - timedelta(hours=1)
    trip = Trip(CHICAGO, DENVER, departure, load_lb, interval)
    return plan_trip(trip, [routes or provider()], weather or FakeWeather(now), now)


def test_trip_crossing_midnight_time_zones_and_daylight_saving():
    # 00:30 in Chicago, 90 minutes before the clocks move forward.
    departure = datetime(2027, 3, 14, 6, 30, tzinfo=UTC)
    now = departure - timedelta(hours=8)
    weather = FakeWeather(now, wind_speed_10m=lambda hour: float(hour))

    result = plan_trip(
        Trip(CHICAGO, DENVER, departure, 20_000, 50), [provider()], weather, now
    )

    checkpoints = result.routes[0].checkpoints
    first, last = checkpoints[0], checkpoints[-1]
    assert (first.timezone, last.timezone) == ("America/Chicago", "America/Denver")
    assert last.checkpoint.eta_utc == departure + timedelta(hours=15)
    # The forecast starts on 13 March, so hour 30.5 is the departure.
    assert first.conditions.wind_mph == 30.5
    assert last.conditions.wind_mph == 45.5


def test_heavier_load_changes_the_rating_without_new_routing_calls():
    departure = datetime(2027, 1, 5, 14, tzinfo=UTC)
    windy = FakeWeather(departure, wind_speed_10m=lambda hour: 47.0)
    routes = provider()

    light = plan(departure, windy, load_lb=20_000, routes=routes)
    heavy = plan(departure, windy, load_lb=42_000, interval=10, routes=routes)

    assert light.travel_advised
    assert not heavy.travel_advised
    assert heavy.reason.startswith("Do not depart.")
    assert len(routes.calls) == 1


def test_route_ids_follow_the_provider_order_and_not_the_ranking():
    departure = datetime(2027, 1, 5, 14, tzinfo=UTC)

    class WindyInTheSouth(FakeWeather):
        def hourly(self, locations, forecast_days):
            calm = super().hourly(locations, forecast_days)
            return [
                series
                | {
                    "wind_speed_10m": [50.0 if lat < 40.5 else 0.0]
                    * len(series["time"])
                }
                for (lat, _), series in zip(locations, calm, strict=True)
            ]

    result = plan(departure, WindyInTheSouth(departure))

    assert [route.id for route in result.routes][-1] == "r3"
