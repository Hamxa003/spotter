from datetime import UTC, datetime

import pytest
from rest_framework.test import APIClient

from routing import views
from routing.clients.base import NoRouteError, ProviderUnavailableError
from tests.builders import FakeProvider, FakeWeather, straight_line

NOW = datetime(2027, 1, 5, 12, tzinfo=UTC)

TRIP = {
    "origin": {"label": "West", "lat": 40.0, "lon": -100.0},
    "destination": {"label": "East", "lat": 40.0, "lon": -98.0},
    "departure": "2027-01-05T08:00",
    "load_lb": 42_000,
    "interval_miles": 25,
}


@pytest.fixture(autouse=True)
def fixed_now(monkeypatch):
    monkeypatch.setattr("django.utils.timezone.now", lambda: NOW)


def use(monkeypatch, *responses, **weather):
    provider = FakeProvider("valhalla", *responses)
    monkeypatch.setattr(views, "routing_providers", lambda: [provider])
    monkeypatch.setattr(views, "weather_client", lambda: FakeWeather(NOW, **weather))


def three_roads():
    return [straight_line(100, hours, lat=40 + hours - 2) for hours in (2, 2.2, 2.4)]


def post(body):
    return APIClient().post("/api/trips/plan", body, format="json")


def test_plan_matches_the_contract(monkeypatch):
    use(monkeypatch, three_roads(), wind_speed_10m=lambda hour: 27.1)

    response = post(TRIP)

    assert response.status_code == 200
    body = response.json()
    assert body.keys() == {
        "provider",
        "departure_utc",
        "recommended_route_id",
        "travel_advised",
        "reason",
        "notices",
        "routes",
    }
    assert body["departure_utc"] == "2027-01-05T14:00:00Z"
    assert body["recommended_route_id"] == "r1"
    assert body["travel_advised"] is True
    assert [route["rank"] for route in body["routes"]] == [1, 2, 3]

    route = body["routes"][0]
    assert route["distance_miles"] == 100
    assert route["duration_s"] == 7200
    assert route["geometry"][0] == [-100.0, 40.0]
    assert route["summary"] == {
        "miles_by_level": {
            "low": 0,
            "moderate": 100.0,
            "high": 0,
            "severe": 0,
            "no_travel": 0,
        },
        "average_risk": 1.0,
        "max_level": "moderate",
    }
    assert route["checkpoints"][1] == {
        "mile": 25.0,
        "lat": 40.0,
        "lon": pytest.approx(-99.53, abs=0.01),
        "eta_utc": "2027-01-05T14:30:00Z",
        "timezone": "America/Chicago",
        "wind_mph": 27.1,
        "gust_mph": 0.0,
        "rain_in_hr": 0.0,
        "snow_in_hr": 0.0,
        "level": "moderate",
        "cause": "wind",
        "load_adjusted": False,
    }


@pytest.mark.parametrize(
    "change, message",
    [
        pytest.param({"departure": "2027-01-05T05:00"}, "past", id="past"),
        pytest.param({"departure": "tomorrow"}, "local time", id="not a date"),
        pytest.param({"departure": "0001-01-01T00:00"}, "past", id="first year"),
        pytest.param({"departure": "9999-12-31T23:00"}, "forecast", id="last year"),
        pytest.param(
            {"departure": "2027-01-05T08:00Z"}, "local time", id="with offset"
        ),
        pytest.param({"destination": TRIP["origin"]}, "different", id="same place"),
        pytest.param({"load_lb": 0}, "above zero", id="no load"),
        pytest.param({"load_lb": -5}, "above zero", id="negative load"),
        pytest.param({"load_lb": 80_001}, "80000", id="overweight"),
        pytest.param({"load_lb": "nan"}, "load_lb", id="not a number"),
        pytest.param({"interval_miles": 15}, "interval_miles", id="interval"),
        pytest.param(
            {"origin": {"label": "x", "lat": 91, "lon": 0}}, "origin.lat", id="lat"
        ),
        pytest.param({"origin": None}, "origin", id="no origin"),
    ],
)
def test_invalid_input(monkeypatch, change, message):
    use(monkeypatch)

    response = post(TRIP | change)

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "invalid_input"
    assert message in error["message"]


def test_malformed_json():
    response = APIClient().post("/api/trips/plan", "{", content_type="application/json")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "parse_error"


def test_trip_ending_after_the_forecast(monkeypatch):
    use(monkeypatch, three_roads())

    response = post(TRIP | {"departure": "2027-01-20T16:00"})

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "beyond_forecast"


@pytest.mark.parametrize(
    "failure, status, code",
    [
        (NoRouteError(), 422, "no_route"),
        (ProviderUnavailableError(), 503, "provider_unavailable"),
    ],
)
def test_routing_failures(monkeypatch, failure, status, code):
    use(monkeypatch, failure)

    response = post(TRIP)

    assert response.status_code == status
    assert response.json()["error"]["code"] == code


def test_missing_weather_is_an_error(monkeypatch):
    use(monkeypatch, three_roads(), rain=lambda hour: None)

    response = post(TRIP)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "weather_unavailable"


def test_geocode(monkeypatch):
    places = [{"label": "Chicago, Illinois", "lat": 41.9, "lon": -87.6}]

    class Geocoder:
        def search(self, query):
            assert query == "chic"
            return places

    monkeypatch.setattr(views, "geocoder", Geocoder)

    assert APIClient().get("/api/geocode?q=chic").json() == places


def test_geocode_needs_a_query():
    response = APIClient().get("/api/geocode?q=c")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_input"


def post_heatmap(**changes):
    body = {
        "departure_utc": "2027-01-05T14:00:00Z",
        "routes": [[[-100.0, 40.0], [-98.0, 40.0]]],
        **changes,
    }
    return APIClient().post("/api/heatmap", body, format="json")


def test_heatmap_matches_the_contract(monkeypatch):
    use(monkeypatch)

    response = post_heatmap()

    assert response.status_code == 200
    body = response.json()
    assert body.keys() == {"hours", "points", "wind", "rain", "snow"}
    assert body["hours"] == list(range(49))
    assert len(body["wind"]) == len(body["points"]) > 0


@pytest.mark.parametrize(
    "changes",
    [
        {"routes": []},
        {"routes": [[[-100.0, 40.0]]]},
        {"routes": [[[-200.0, 40.0], [-98.0, 40.0]]]},
        {"routes": [[[-170.0, 0.0], [0.0, 0.0], [170.0, 0.0]] * 2]},
        {"departure_utc": "2027-01-01T00:00:00Z"},
        {"departure_utc": "2027-03-01T00:00:00Z"},
        {"departure_utc": "9999-12-31T23:00:00Z"},
    ],
)
def test_heatmap_rejects_bad_input(monkeypatch, changes):
    use(monkeypatch)

    response = post_heatmap(**changes)

    assert response.status_code == 400
    assert response.json()["error"]["message"]
