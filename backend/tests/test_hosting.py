import gzip
import json

FRONTEND = "https://app.example.com"


def test_large_responses_are_compressed(client, monkeypatch):
    places = [{"label": "Dallas, Texas" * 5, "lat": 32.8, "lon": -96.8}] * 5
    geocoder = type("Geocoder", (), {"search": lambda self, query: places})
    monkeypatch.setattr("routing.views.geocoder", geocoder)

    response = client.get("/api/geocode?q=dal", headers={"accept-encoding": "gzip"})

    assert response.headers["Content-Encoding"] == "gzip"
    assert json.loads(gzip.decompress(response.content)) == places


def test_only_listed_origins_may_call_the_api(client, settings):
    settings.CORS_ALLOWED_ORIGINS = [FRONTEND]

    allowed = client.get("/api/health", headers={"origin": FRONTEND})
    other = client.get("/api/health", headers={"origin": "https://other.example.com"})

    assert allowed.headers["Access-Control-Allow-Origin"] == FRONTEND
    assert "Access-Control-Allow-Origin" not in other.headers
