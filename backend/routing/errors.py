import logging

from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler

from routing.clients.base import (
    DistanceLimitError,
    NoRouteError,
    ProviderUnavailableError,
)
from routing.services.weather import BeyondForecastError, WeatherUnavailableError

logger = logging.getLogger(__name__)

SERVICE_ERRORS = {
    BeyondForecastError: (400, "beyond_forecast", None),
    NoRouteError: (422, "no_route", "No route was found between these places."),
    DistanceLimitError: (422, "no_route", "This trip is too long to route."),
    ProviderUnavailableError: (
        503,
        "provider_unavailable",
        "A map or weather service is not responding. Try again in a minute.",
    ),
    WeatherUnavailableError: (
        503,
        "weather_unavailable",
        "Weather data is missing for part of this trip, so it cannot be rated.",
    ),
}


def handle_error(error: Exception, context: dict) -> Response | None:
    if type(error) in SERVICE_ERRORS:
        status, code, message = SERVICE_ERRORS[type(error)]
        if status >= 500:
            logger.warning("%s: %s", code, error)
        return _error(status, code, message or str(error))

    response = exception_handler(error, context)
    if response is None:
        return None
    if isinstance(error, ValidationError):
        return _error(400, "invalid_input", _first_message(error.detail))
    if isinstance(error, APIException):
        return _error(response.status_code, error.default_code, str(error.detail))
    return response


def _error(status: int, code: str, message: str) -> Response:
    return Response({"error": {"code": code, "message": message}}, status=status)


def _first_message(detail, field: str = "") -> str:
    if isinstance(detail, dict):
        key, value = next(iter(detail.items()))
        if key != "non_field_errors":
            field = f"{field}.{key}" if field else key
        return _first_message(value, field)
    if isinstance(detail, list):
        return _first_message(detail[0], field)
    return f"{field}: {detail}" if field else str(detail)
