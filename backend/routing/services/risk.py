import math
from dataclasses import dataclass
from enum import IntEnum


class Level(IntEnum):
    LOW = 0
    MODERATE = 1
    HIGH = 2
    SEVERE = 3
    NO_TRAVEL = 4


@dataclass(frozen=True)
class Risk:
    level: Level
    cause: str | None
    load_adjusted: bool


def classify(wind: float, rain: float, snow: float, load_lb: float) -> Risk:
    """Wind is sustained mph, rain and snow are inches per hour."""
    # A NaN fails every comparison and would otherwise be rated Low.
    if not all(math.isfinite(value) for value in (wind, rain, snow)):
        raise ValueError("Weather values must be finite numbers")

    levels = {
        "wind": _wind_level(wind),
        "rain": _rain_level(rain),
        "snow": _snow_level(snow),
    }
    cause = max(levels, key=levels.get)
    worst = levels[cause]

    loaded_wind = _apply_load(levels["wind"], load_lb)
    if loaded_wind > worst:
        return Risk(loaded_wind, "wind", load_adjusted=True)
    return Risk(worst, cause if worst > Level.LOW else None, load_adjusted=False)


def _wind_level(mph: float) -> Level:
    if mph >= 55:
        return Level.NO_TRAVEL
    if mph >= 45:
        return Level.SEVERE
    if mph >= 35:
        return Level.HIGH
    if mph >= 25:
        return Level.MODERATE
    return Level.LOW


def _rain_level(inches: float) -> Level:
    if inches > 1.00:
        return Level.NO_TRAVEL
    if inches >= 0.50:
        return Level.SEVERE
    if inches >= 0.25:
        return Level.HIGH
    if inches >= 0.10:
        return Level.MODERATE
    return Level.LOW


def _snow_level(inches: float) -> Level:
    if inches > 3.0:
        return Level.NO_TRAVEL
    if inches >= 2.0:
        return Level.SEVERE
    if inches >= 1.0:
        return Level.HIGH
    if inches >= 0.5:
        return Level.MODERATE
    return Level.LOW


def _apply_load(wind_level: Level, load_lb: float) -> Level:
    if wind_level == Level.SEVERE and load_lb > 30_000:
        return Level.NO_TRAVEL
    if wind_level == Level.HIGH and load_lb > 40_000:
        return Level.SEVERE
    return wind_level
