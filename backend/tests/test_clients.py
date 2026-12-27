import json
from itertools import pairwise
from pathlib import Path

import httpx
import pytest

from routing.clients.base import (
    DistanceLimitError,
    NoRouteError,
    ProviderUnavailableError,
    Throttle,
)
from routing.clients.osrm import OsrmClient
from routing.clients.valhalla import ValhallaClient

FIXTURES = Path(__file__).parent / "fixtures"
STOPS = [(-86.1581, 39.7684), (-86.0134, 39.9568)]


def fixture(name):
    return json.loads((FIXTURES / name).read_text())


def make_client(client_class, status, body=None, requests=None):
    def respond(request):
        if requests is not None:
            requests.append(request)
        if body is None:
            raise httpx.ConnectTimeout("timed out")
        return httpx.Response(status, json=body)

    http = httpx.Client(transport=httpx.MockTransport(respond))
    return client_class("https://router.test", http, Throttle(0))


def assert_usable(line):
    assert all(a <= b for a, b in pairwise(line.miles))
    assert all(a <= b for a, b in pairwise(line.seconds))
    assert line.points[0] == pytest.approx(STOPS[0], abs=0.01)
    assert line.points[-1] == pytest.approx(STOPS[1], abs=0.01)


def test_valhalla_returns_the_main_route_and_alternatives():
    body = fixture("valhalla_routes.json")

    lines = make_client(ValhallaClient, 200, body).routes(STOPS)

    assert len(lines) == 1 + len(body["alternates"])
    summary = body["trip"]["summary"]
    assert lines[0].distance_miles == pytest.approx(summary["length"])
    assert lines[0].duration_s == pytest.approx(summary["time"], abs=1)
    for line in lines:
        assert_usable(line)


def test_osrm_returns_routes_in_miles():
    body = fixture("osrm_routes.json")

    lines = make_client(OsrmClient, 200, body).routes(STOPS)

    assert len(lines) == len(body["routes"])
    route = body["routes"][0]
    assert lines[0].distance_miles == pytest.approx(route["distance"] / 1609.344)
    assert lines[0].duration_s == pytest.approx(route["duration"], abs=1)
    for line in lines:
        assert_usable(line)


def test_valhalla_waypoints_pass_through_without_asking_for_alternatives():
    requests = []
    client = make_client(ValhallaClient, 200, fixture("valhalla_routes.json"), requests)

    client.routes([STOPS[0], (-86.1, 39.85), STOPS[1]])

    payload = json.loads(requests[0].content)
    assert payload["costing"] == "truck"
    assert payload["locations"][1]["type"] == "through"
    assert "alternates" not in payload


def test_valhalla_distance_limit():
    client = make_client(ValhallaClient, 400, fixture("valhalla_distance_limit.json"))

    with pytest.raises(DistanceLimitError):
        client.routes(STOPS)


@pytest.mark.parametrize(
    "client_class, body",
    [
        (ValhallaClient, {"error_code": 442, "error": "No path could be found"}),
        (OsrmClient, {"code": "NoRoute", "message": "Impossible route"}),
    ],
)
def test_no_route(client_class, body):
    with pytest.raises(NoRouteError):
        make_client(client_class, 400, body).routes(STOPS)


@pytest.mark.parametrize("client_class", [ValhallaClient, OsrmClient])
@pytest.mark.parametrize(
    "status, body",
    [
        pytest.param(200, None, id="timeout"),
        pytest.param(429, {}, id="rate limited"),
        pytest.param(503, {}, id="server error"),
    ],
)
def test_outage(client_class, status, body):
    with pytest.raises(ProviderUnavailableError):
        make_client(client_class, status, body).routes(STOPS)
