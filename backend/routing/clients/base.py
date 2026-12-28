import threading
import time
from typing import Any

import httpx

# The public servers ask callers to identify themselves. Valhalla reads X-Client-Id.
CLIENT_NAME = "truck-route-planner"
# A short connect timeout lets the retry happen while the user is still waiting.
TIMEOUT = httpx.Timeout(20, connect=6)
ATTEMPTS = 2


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
    headers = {"User-Agent": CLIENT_NAME, "X-Client-Id": CLIENT_NAME}
    return httpx.Client(timeout=TIMEOUT, headers=headers)


def request_json(
    http: httpx.Client,
    method: str,
    url: str,
    throttle: Throttle | None = None,
    **kwargs,
) -> tuple[int, Any]:
    """Outages, rate limits and server errors are retried once."""
    for attempt in range(ATTEMPTS):
        if throttle:
            throttle.wait()
        try:
            response = http.request(method, url, **kwargs)
            status = response.status_code
            if status in (200, 400):
                return status, response.json()
            # The body says which limit was hit, which the status alone does not.
            reason = response.text[:200]
            failure = ProviderUnavailableError(f"{url} returned {status}: {reason}")
            retryable = status == 429 or status >= 500
        except (httpx.HTTPError, ValueError) as error:
            failure = ProviderUnavailableError(f"Request to {url} failed")
            failure.__cause__ = error
            retryable = True
        if not retryable or attempt == ATTEMPTS - 1:
            raise failure
