from datetime import timedelta

from routing.clients.open_meteo import VARIABLES
from routing.services.geo import RouteLine, build_route_line, segment_miles


def straight_line(miles: float, hours: float, lat: float = 40.0) -> RouteLine:
    """Runs due east, so distances are easy to reason about."""
    degrees_per_mile = 1 / segment_miles([(-100, lat), (-99, lat)])[0]
    points = [(-100.0, lat), (-100 + miles * degrees_per_mile, lat)]
    return build_route_line(points, [hours * 3600], miles)


class FakeWeather:
    """Calm and dry unless a variable is given a function of the hour index."""

    def __init__(self, now, **variables):
        self.start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        self.variables = variables
        self.batches = []

    def hourly(self, locations, forecast_days):
        self.batches.append(list(locations))
        hours = range(forecast_days * 24)
        series = {
            "time": [
                (self.start + timedelta(hours=hour)).strftime("%Y-%m-%dT%H:%M")
                for hour in hours
            ]
        }
        for name in VARIABLES:
            value = self.variables.get(name, lambda hour: 0.0)
            series[name] = [value(hour) for hour in hours]
        return [series for _ in locations]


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
