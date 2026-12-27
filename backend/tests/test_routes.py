import pytest

from routing.clients.base import (
    DistanceLimitError,
    NoRouteError,
    ProviderUnavailableError,
)
from routing.services.routes import CAR_PROFILE_NOTICE, select_routes
from tests.builders import straight_line

ORIGIN, DESTINATION = (-100.0, 40.0), (-98.0, 40.0)


def road(number, hours=2.0):
    """Roads with different numbers are far enough apart to share nothing."""
    return straight_line(100, hours, lat=40 + number * 0.2)


class FakeProvider:
    def __init__(self, name, *responses):
        self.name = name
        self.responses = list(responses)
        self.calls = []

    def routes(self, stops):
        self.calls.append(stops)
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def select(*providers):
    return select_routes(ORIGIN, DESTINATION, providers)


def test_three_alternatives_need_no_detour():
    provider = FakeProvider("valhalla", [road(0), road(1), road(2)])

    selection = select(provider, FakeProvider("osrm"))

    assert selection.provider == "valhalla"
    assert len(selection.routes) == 3
    assert selection.notices == []
    assert len(provider.calls) == 1


def test_detours_fill_the_gap_on_alternating_sides():
    provider = FakeProvider("valhalla", [road(0)], [road(1)], [road(2)])

    selection = select(provider, FakeProvider("osrm"))

    assert selection.routes == [road(0), road(1), road(2)]
    first, second = (stops[1] for stops in provider.calls[1:])
    assert first[1] > 40 > second[1]


@pytest.mark.parametrize(
    "rejected",
    [
        pytest.param(road(0), id="duplicate of a kept route"),
        pytest.param(road(3, hours=3.1), id="more than 1.5 times the fastest"),
    ],
)
def test_unsuitable_candidates_are_rejected(rejected):
    provider = FakeProvider(
        "valhalla", [road(0), rejected], [rejected], [road(1)], [road(2, hours=3)]
    )

    selection = select(provider, FakeProvider("osrm"))

    assert selection.routes == [road(0), road(1), road(2, hours=3)]


def test_fewer_than_three_routes_are_returned_with_a_notice():
    detours = [NoRouteError(), [road(0)], [road(1)], NoRouteError()]
    provider = FakeProvider("valhalla", [road(0)], *detours)

    selection = select(provider, FakeProvider("osrm"))

    assert selection.routes == [road(0), road(1)]
    assert selection.notices == ["Only 2 routes could be found for this trip."]


@pytest.mark.parametrize("error", [DistanceLimitError(), ProviderUnavailableError()])
@pytest.mark.parametrize("earlier_routes", [[], [[road(0)]]], ids=["main", "detour"])
def test_fallback_restarts_the_whole_selection(error, earlier_routes):
    valhalla = FakeProvider("valhalla", *earlier_routes, error)
    osrm = FakeProvider("osrm", [road(4), road(5), road(6)])

    selection = select(valhalla, osrm)

    assert selection.provider == "osrm"
    assert selection.routes == [road(4), road(5), road(6)]
    assert selection.notices == [CAR_PROFILE_NOTICE]


def test_outage_of_the_last_provider_keeps_the_routes_already_found():
    osrm = FakeProvider("osrm", [road(0)], ProviderUnavailableError())

    selection = select(FakeProvider("valhalla", ProviderUnavailableError()), osrm)

    assert selection.routes == [road(0)]
    assert selection.notices == [
        CAR_PROFILE_NOTICE,
        "Only 1 route could be found for this trip.",
    ]


def test_outage_of_every_provider_is_reported():
    with pytest.raises(ProviderUnavailableError):
        select(
            FakeProvider("valhalla", ProviderUnavailableError()),
            FakeProvider("osrm", ProviderUnavailableError()),
        )
