from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from routing.services.risk import Level

LEVEL_NAMES = {Level.NO_TRAVEL: "No Travel", Level.SEVERE: "Severe", Level.HIGH: "High"}


class Checkpoint(Protocol):
    level: Level
    covered_miles: float


@dataclass(frozen=True)
class Summary:
    miles_by_level: dict[Level, float]
    average_risk: float
    max_level: Level


class Route(Protocol):
    summary: Summary
    duration_s: float


def summarize(checkpoints: Sequence[Checkpoint]) -> Summary:
    miles = dict.fromkeys(Level, 0.0)
    for checkpoint in checkpoints:
        miles[checkpoint.level] += checkpoint.covered_miles

    total = sum(miles.values())
    if total <= 0:
        raise ValueError("A route needs checkpoints that cover some distance")

    return Summary(
        miles_by_level=miles,
        average_risk=sum(level * distance for level, distance in miles.items()) / total,
        max_level=max(checkpoint.level for checkpoint in checkpoints),
    )


def rank(routes: Sequence[Route]) -> list[Route]:
    return sorted(routes, key=_ranking_key)


def travel_advised(route: Route) -> bool:
    return route.summary.miles_by_level[Level.NO_TRAVEL] == 0


def explain(ranked: Sequence[Route]) -> str:
    winner = ranked[0]
    if not travel_advised(winner):
        miles = _format_miles(winner.summary.miles_by_level[Level.NO_TRAVEL])
        return (
            "Do not depart. Every route has No Travel conditions. "
            f"This is the least risky one, with {miles} No Travel miles."
        )

    lead = _describe_severe(winner)
    if len(ranked) == 1:
        return f"{lead} It is the only route found."

    fastest = min(ranked, key=lambda route: route.duration_s)
    if winner.duration_s <= fastest.duration_s:
        return f"{lead} It is also the fastest route."

    delay = _format_duration(winner.duration_s - fastest.duration_s)
    advantage = _describe_advantage(winner, fastest)
    return f"{lead} {delay} slower than the fastest route, with {advantage}."


def _ranking_key(route: Route) -> tuple[float, ...]:
    # Rounded so that floating point noise cannot settle a tie before travel time does.
    miles = route.summary.miles_by_level
    return (
        round(miles[Level.NO_TRAVEL], 1),
        round(miles[Level.SEVERE], 1),
        round(miles[Level.HIGH], 1),
        round(route.summary.average_risk, 2),
        route.duration_s,
    )


def _describe_severe(route: Route) -> str:
    severe = route.summary.miles_by_level[Level.SEVERE]
    if round(severe, 1) == 0:
        return "No Severe miles."
    return f"{_format_miles(severe)} Severe miles."


def _describe_advantage(winner: Route, fastest: Route) -> str:
    winner_miles = winner.summary.miles_by_level
    fastest_miles = fastest.summary.miles_by_level
    for level, name in LEVEL_NAMES.items():
        saved = round(fastest_miles[level] - winner_miles[level], 1)
        if saved > 0:
            return f"{_format_miles(saved)} fewer {name} miles"
    return "a lower average risk"


def _format_miles(miles: float) -> str:
    return "less than 1" if miles < 1 else f"{miles:.0f}"


def _format_duration(seconds: float) -> str:
    minutes = round(seconds / 60)
    if minutes < 1:
        return "Under 1 min"
    hours, minutes = divmod(minutes, 60)
    if not hours:
        return f"{minutes} min"
    return f"{hours} h {minutes} min" if minutes else f"{hours} h"
