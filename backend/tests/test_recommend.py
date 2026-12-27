from dataclasses import dataclass

import pytest

from routing.services.recommend import (
    Summary,
    explain,
    rank,
    summarize,
    travel_advised,
)
from routing.services.risk import Level


@dataclass
class Checkpoint:
    level: Level
    covered_miles: float


@dataclass
class Route:
    name: str
    summary: Summary
    duration_s: float


def make_route(
    name, *, no_travel=0, severe=0, high=0, moderate=0, low=100, hours=10.0
) -> Route:
    miles = [low, moderate, high, severe, no_travel]
    checkpoints = [
        Checkpoint(level, distance)
        for level, distance in zip(Level, miles, strict=True)
        if distance
    ]
    return Route(name, summarize(checkpoints), hours * 3600)


def names(routes):
    return [route.name for route in routes]


def test_summary_weights_average_risk_by_miles():
    summary = summarize(
        [
            Checkpoint(Level.LOW, 60),
            Checkpoint(Level.HIGH, 30),
            Checkpoint(Level.NO_TRAVEL, 10),
            Checkpoint(Level.HIGH, 20),
        ]
    )

    assert summary.miles_by_level == {
        Level.LOW: 60,
        Level.MODERATE: 0,
        Level.HIGH: 50,
        Level.SEVERE: 0,
        Level.NO_TRAVEL: 10,
    }
    assert summary.average_risk == pytest.approx((50 * 2 + 10 * 4) / 120)
    assert summary.max_level == Level.NO_TRAVEL


def test_summary_needs_some_distance():
    with pytest.raises(ValueError):
        summarize([])


@pytest.mark.parametrize(
    "better, worse",
    [
        pytest.param(
            {"severe": 90, "low": 10, "hours": 12},
            {"no_travel": 1, "low": 99},
            id="no travel miles",
        ),
        pytest.param(
            {"high": 90, "low": 10, "hours": 12},
            {"severe": 1, "low": 99},
            id="severe miles",
        ),
        pytest.param(
            {"moderate": 90, "low": 10, "hours": 12},
            {"high": 1, "low": 99},
            id="high miles",
        ),
        pytest.param({"hours": 12}, {"moderate": 50, "low": 50}, id="average risk"),
        pytest.param({"hours": 9}, {"hours": 10}, id="travel time"),
    ],
)
def test_each_ranking_rule_decides_on_its_own(better, worse):
    routes = [make_route("worse", **worse), make_route("better", **better)]

    assert names(rank(routes)) == ["better", "worse"]


def test_floating_point_noise_does_not_outrank_travel_time():
    slow = make_route("slow", high=0.3, hours=12)
    fast = make_route("fast", high=0.1 + 0.2, hours=10)

    assert names(rank([slow, fast])) == ["fast", "slow"]


def test_all_routes_no_travel():
    ranked = rank(
        [
            make_route("worse", no_travel=40, hours=9),
            make_route("least risky", no_travel=12, hours=11),
        ]
    )

    assert names(ranked) == ["least risky", "worse"]
    assert not travel_advised(ranked[0])
    assert explain(ranked) == (
        "Do not depart. Every route has No Travel conditions. "
        "This is the least risky one, with 12 No Travel miles."
    )


def test_reason_compares_winner_with_fastest_route():
    ranked = rank(
        [
            make_route("fastest", high=75, low=700, hours=10),
            make_route("winner", low=800, hours=10 + 14 / 60),
        ]
    )

    assert travel_advised(ranked[0])
    assert explain(ranked) == (
        "No Severe miles. 14 min slower than the fastest route, "
        "with 75 fewer High miles."
    )


@pytest.mark.parametrize(
    "winner, fastest, expected",
    [
        pytest.param(
            {"low": 100},
            {"no_travel": 5},
            "No Severe miles. 1 h 30 min slower than the fastest route, "
            "with 5 fewer No Travel miles.",
            id="no travel",
        ),
        pytest.param(
            {"severe": 20},
            {"severe": 55},
            "20 Severe miles. 1 h 30 min slower than the fastest route, "
            "with 35 fewer Severe miles.",
            id="severe",
        ),
        pytest.param(
            {"low": 100},
            {"moderate": 50},
            "No Severe miles. 1 h 30 min slower than the fastest route, "
            "with a lower average risk.",
            id="average risk",
        ),
    ],
)
def test_reason_names_the_first_rule_that_separates_them(winner, fastest, expected):
    ranked = rank(
        [
            make_route("winner", hours=11.5, **winner),
            make_route("fastest", hours=10, **fastest),
        ]
    )

    assert explain(ranked) == expected


def test_reason_when_the_winner_is_fastest():
    ranked = rank([make_route("a", hours=9), make_route("b", hours=10)])

    assert explain(ranked) == "No Severe miles. It is also the fastest route."


def test_reason_with_a_single_route():
    assert explain([make_route("a")]) == "No Severe miles. It is the only route found."
