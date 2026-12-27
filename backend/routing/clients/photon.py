import httpx

from routing.clients.base import ProviderUnavailableError, request_json

RESULT_LIMIT = 5


class PhotonClient:
    def __init__(self, base_url: str, http: httpx.Client):
        self.base_url = base_url.rstrip("/")
        self.http = http

    def search(self, query: str) -> list[dict]:
        status, body = request_json(
            self.http,
            "GET",
            f"{self.base_url}/api/",
            params={"q": query, "limit": RESULT_LIMIT, "lang": "en"},
        )
        if status != 200:
            raise ProviderUnavailableError("The place search returned an error")

        places = {}
        for feature in body["features"]:
            label = _label(feature["properties"])
            lon, lat = feature["geometry"]["coordinates"]
            if label:
                places.setdefault(label, {"label": label, "lat": lat, "lon": lon})
        return list(places.values())


def _label(properties: dict) -> str:
    street = " ".join(
        properties[key] for key in ("housenumber", "street") if key in properties
    )
    parts = [
        properties.get("name") or street,
        properties.get("city"),
        properties.get("state"),
        properties.get("country"),
    ]
    return ", ".join(dict.fromkeys(part for part in parts if part))
