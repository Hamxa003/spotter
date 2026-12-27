import threading
import time

import httpx

USER_AGENT = "truck-route-planner"
TIMEOUT_SECONDS = 20


class RoutingError(Exception):
    pass


class NoRouteError(RoutingError):
    pass


class DistanceLimitError(RoutingError):
    pass


class ProviderUnavailableError(RoutingError):
    pass


class Throttle:
    """Spaces out calls to a shared public server."""

    def __init__(self, interval_s: float):
        self.interval_s = interval_s
        self._lock = threading.Lock()
        self._next_call = 0.0

    def wait(self) -> None:
        with self._lock:
            time.sleep(max(self._next_call - time.monotonic(), 0))
            self._next_call = time.monotonic() + self.interval_s


def new_http_client() -> httpx.Client:
    return httpx.Client(timeout=TIMEOUT_SECONDS, headers={"User-Agent": USER_AGENT})


def request_json(
    http: httpx.Client, method: str, url: str, **kwargs
) -> tuple[int, dict]:
    try:
        response = http.request(method, url, **kwargs)
        body = response.json()
    except (httpx.HTTPError, ValueError) as error:
        raise ProviderUnavailableError(f"Request to {url} failed") from error

    if response.status_code not in (200, 400):
        raise ProviderUnavailableError(f"{url} returned {response.status_code}")
    return response.status_code, body
