import httpx

from routing.clients.base import ProviderUnavailableError, request_json

VARIABLES = ("wind_speed_10m", "wind_gusts_10m", "rain", "showers", "snowfall")


class OpenMeteoClient:
    def __init__(self, base_url: str, http: httpx.Client):
        self.base_url = base_url.rstrip("/")
        self.http = http

    def hourly(
        self, locations: list[tuple[float, float]], forecast_days: int
    ) -> list[dict]:
        """Hourly UTC series for each (latitude, longitude), starting today."""
        params = {
            "latitude": ",".join(str(lat) for lat, _ in locations),
            "longitude": ",".join(str(lon) for _, lon in locations),
            "hourly": ",".join(VARIABLES),
            "wind_speed_unit": "mph",
            "precipitation_unit": "inch",
            "forecast_days": forecast_days,
        }
        status, body = request_json(
            self.http, "GET", f"{self.base_url}/v1/forecast", params=params
        )
        # A single location comes back as an object instead of a list.
        results = body if isinstance(body, list) else [body]
        if status != 200 or len(results) != len(locations):
            raise ProviderUnavailableError("The weather service returned bad data")
        return [result["hourly"] for result in results]
