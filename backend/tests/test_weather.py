from datetime import UTC, datetime, timedelta

import pytest

from routing.services.timezones import local_to_utc, timezone_at
from routing.services.weather import (
    BeyondForecastError,
    Forecast,
    WeatherUnavailableError,
    fetch_forecasts,
    forecast_days_needed,
    grid_locations,
)
from tests.builders import FakeWeather

NOW = datetime(2027, 1, 5, 6, tzinfo=UTC)
START = datetime(2027, 1, 5, tzinfo=UTC)


def at(hour, minute=0):
    return START + timedelta(hours=hour, minutes=minute)


def make_forecast(**variables):
    values = {name: [0.0] * 48 for name in ("wind", "gust", "rain", "showers", "snow")}
    for name, changes in variables.items():
        for hour, value in changes.items():
            values[name][hour] = value
    return Forecast(START, **values)


@pytest.mark.parametrize(
    "name, field", [("rain", "rain_in_hr"), ("snow", "snow_in_hr")]
)
def test_rain_and_snow_use_the_hour_that_ends_after_the_eta(name, field):
    forecast = make_forecast(**{name: {14: 0.1, 15: 0.7, 16: 0.2}})

    assert getattr(forecast.at(at(14, 20)), field) == 0.7
    assert getattr(forecast.at(at(15)), field) == 0.7
    assert getattr(forecast.at(at(15, 1)), field) == 0.2


def test_rain_includes_showers_without_float_noise():
    forecast = make_forecast(rain={15: 0.7}, showers={15: 0.1})

    assert forecast.at(at(15)).rain_in_hr == 0.8


def test_wind_is_interpolated_between_hours():
    forecast = make_forecast(wind={14: 20, 15: 40}, gust={14: 30, 15: 50})

    conditions = forecast.at(at(14, 15))

    assert conditions.wind_mph == pytest.approx(25)
    assert conditions.gust_mph == 50
    assert forecast.at(at(14)).wind_mph == 20


def test_matching_across_midnight():
    forecast = make_forecast(wind={23: 10, 24: 30}, rain={23: 0.1, 24: 0.6})

    conditions = forecast.at(at(23, 30))

    assert conditions.wind_mph == pytest.approx(20)
    assert conditions.rain_in_hr == 0.6


@pytest.mark.parametrize("name", ["wind", "gust", "rain", "showers", "snow"])
def test_a_missing_value_is_never_treated_as_calm(name):
    forecast = make_forecast(**{name: {15: None}})

    with pytest.raises(WeatherUnavailableError):
        forecast.at(at(14, 30))


@pytest.mark.parametrize("moment", [at(-1), at(47, 30)])
def test_times_outside_the_forecast_are_an_error(moment):
    with pytest.raises(WeatherUnavailableError):
        make_forecast().at(moment)


def test_locations_are_deduplicated_batched_and_cached():
    client = FakeWeather(NOW)
    locations = [(30 + i / 10, -90.0) for i in range(120)]

    forecasts = fetch_forecasts(locations + locations, at(12), NOW, client)
    fetch_forecasts(locations, at(12), NOW, client)

    assert len(forecasts) == 120
    assert sorted(map(len, client.batches)) == [20, 50, 50]


def test_cached_forecast_that_is_too_short_is_fetched_again():
    client = FakeWeather(NOW)
    location = (30.0, -90.0)

    fetch_forecasts([location], at(12), NOW, client)
    forecasts = fetch_forecasts([location], at(60), NOW, client)

    assert len(client.batches) == 2
    assert forecasts[location].end >= at(60)


def test_nearby_points_share_a_grid_location():
    points = [(32.7767, -96.797), (32.81, -96.82)]

    assert grid_locations(points) == [(32.8, -96.8), (32.8, -96.8)]


def test_long_trips_use_a_coarser_grid_to_stay_within_the_limit():
    points = [(40.0, -100 + i / 10) for i in range(900)]

    locations = grid_locations(points)

    assert len(locations) == 900
    assert len(set(locations)) <= 500
    assert all(
        abs(lon - point[1]) <= 0.15
        for (_, lon), point in zip(locations, points, strict=True)
    )


def test_batches_that_succeeded_are_kept_when_another_fails():
    class FailsOnce(FakeWeather):
        def hourly(self, locations, forecast_days):
            series = super().hourly(locations, forecast_days)
            if len(locations) == 20 and len(self.batches) <= 3:
                raise ConnectionError
            return series

    client = FailsOnce(NOW)
    locations = [(30 + i / 10, -90.0) for i in range(120)]

    with pytest.raises(ConnectionError):
        fetch_forecasts(locations, at(12), NOW, client)
    fetch_forecasts(locations, at(12), NOW, client)

    assert [len(batch) for batch in client.batches[3:]] == [20]


def test_forecast_window():
    last_hour = at(16 * 24 - 1)

    assert forecast_days_needed(at(23), NOW) == 1
    assert forecast_days_needed(at(23, 30), NOW) == 2
    assert forecast_days_needed(last_hour, NOW) == 16
    with pytest.raises(BeyondForecastError):
        forecast_days_needed(last_hour + timedelta(minutes=1), NOW)


@pytest.mark.parametrize(
    "local, expected",
    [
        pytest.param("2027-03-14T01:30", "2027-03-14T07:30", id="before spring"),
        pytest.param("2027-03-14T03:30", "2027-03-14T08:30", id="after spring"),
        pytest.param("2027-11-07T00:30", "2027-11-07T05:30", id="before autumn"),
        pytest.param("2027-11-07T03:00", "2027-11-07T09:00", id="after autumn"),
    ],
)
def test_local_departure_across_daylight_saving(local, expected):
    utc = local_to_utc(datetime.fromisoformat(local), 41.88, -87.62)

    assert utc == datetime.fromisoformat(expected).replace(tzinfo=UTC)


def test_timezone_comes_from_the_location():
    assert timezone_at(41.88, -87.62) == "America/Chicago"
    assert timezone_at(39.74, -104.99) == "America/Denver"
