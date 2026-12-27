import pytest

from routing.services.risk import Level, classify

LOW = Level.LOW
MODERATE = Level.MODERATE
HIGH = Level.HIGH
SEVERE = Level.SEVERE
NO_TRAVEL = Level.NO_TRAVEL

LIGHT_LOAD = 20_000


@pytest.mark.parametrize(
    "wind, level",
    [
        (0, LOW),
        (24.9, LOW),
        (25, MODERATE),
        (34, MODERATE),
        (34.6, MODERATE),
        (34.9, MODERATE),
        (35, HIGH),
        (44.9, HIGH),
        (45, SEVERE),
        (54.9, SEVERE),
        (55, NO_TRAVEL),
        (80, NO_TRAVEL),
    ],
)
def test_wind_bands(wind, level):
    assert classify(wind, 0, 0, LIGHT_LOAD).level == level


@pytest.mark.parametrize(
    "rain, level",
    [
        (0, LOW),
        (0.099, LOW),
        (0.10, MODERATE),
        (0.249, MODERATE),
        (0.25, HIGH),
        (0.499, HIGH),
        (0.50, SEVERE),
        (1.00, SEVERE),
        (1.001, NO_TRAVEL),
    ],
)
def test_rain_bands(rain, level):
    assert classify(0, rain, 0, LIGHT_LOAD).level == level


@pytest.mark.parametrize(
    "snow, level",
    [
        (0, LOW),
        (0.49, LOW),
        (0.5, MODERATE),
        (0.99, MODERATE),
        (1.0, HIGH),
        (1.99, HIGH),
        (2.0, SEVERE),
        (3.0, SEVERE),
        (3.01, NO_TRAVEL),
    ],
)
def test_snow_bands(snow, level):
    assert classify(0, 0, snow, LIGHT_LOAD).level == level


LOADS = (30_000, 30_001, 40_000, 40_001)


@pytest.mark.parametrize(
    "wind, levels",
    [
        (10, (LOW, LOW, LOW, LOW)),
        (30, (MODERATE, MODERATE, MODERATE, MODERATE)),
        (35, (HIGH, HIGH, HIGH, SEVERE)),
        (44.9, (HIGH, HIGH, HIGH, SEVERE)),
        (45, (SEVERE, NO_TRAVEL, NO_TRAVEL, NO_TRAVEL)),
        (54.9, (SEVERE, NO_TRAVEL, NO_TRAVEL, NO_TRAVEL)),
        (55, (NO_TRAVEL, NO_TRAVEL, NO_TRAVEL, NO_TRAVEL)),
    ],
)
def test_load_rules_in_each_wind_band(wind, levels):
    results = [classify(wind, 0, 0, load) for load in LOADS]
    unloaded = classify(wind, 0, 0, LIGHT_LOAD).level

    assert tuple(result.level for result in results) == levels
    assert [result.load_adjusted for result in results] == [
        level != unloaded for level in levels
    ]


def test_load_does_not_change_rain_or_snow():
    assert classify(0, 0.6, 0, 80_000).level == SEVERE
    assert classify(0, 0, 2.5, 80_000).level == SEVERE


@pytest.mark.parametrize(
    "wind, rain, snow, level, cause",
    [
        (30, 0.6, 0, SEVERE, "rain"),
        (30, 0.3, 2.5, SEVERE, "snow"),
        (50, 0.3, 0.6, SEVERE, "wind"),
        (10, 0, 0, LOW, None),
    ],
)
def test_worst_condition_sets_level_and_cause(wind, rain, snow, level, cause):
    risk = classify(wind, rain, snow, LIGHT_LOAD)

    assert (risk.level, risk.cause) == (level, cause)


def test_load_is_not_reported_when_rain_already_reaches_the_same_level():
    risk = classify(40, 0.6, 0, 45_000)

    assert (risk.level, risk.cause, risk.load_adjusted) == (SEVERE, "rain", False)


def test_load_is_reported_when_it_raises_wind_above_rain():
    risk = classify(50, 0.6, 0, 45_000)

    assert (risk.level, risk.cause, risk.load_adjusted) == (NO_TRAVEL, "wind", True)


@pytest.mark.parametrize(
    "wind, rain, snow",
    [(float("nan"), 0, 0), (0, float("nan"), 0), (0, 0, float("inf"))],
)
def test_unusable_weather_is_rejected(wind, rain, snow):
    with pytest.raises(ValueError):
        classify(wind, rain, snow, LIGHT_LOAD)
