from django.conf import settings

from routing.clients.base import Throttle, new_http_client
from routing.clients.osrm import OsrmClient
from routing.clients.valhalla import ValhallaClient

_http = new_http_client()
# The public servers ask for about one request per second.
_valhalla_throttle = Throttle(1.0)
_osrm_throttle = Throttle(1.0)


def routing_providers() -> list[ValhallaClient | OsrmClient]:
    """In order of preference."""
    return [
        ValhallaClient(settings.VALHALLA_URL, _http, _valhalla_throttle),
        OsrmClient(settings.OSRM_URL, _http, _osrm_throttle),
    ]
