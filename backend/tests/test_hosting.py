import gzip
import json


def test_large_responses_are_compressed(client, monkeypatch):
    places = [{"label": "Dallas, Texas" * 5, "lat": 32.8, "lon": -96.8}] * 5
    geocoder = type("Geocoder", (), {"search": lambda self, query: places})
    monkeypatch.setattr("routing.views.geocoder", geocoder)

    response = client.get("/api/geocode?q=dal", headers={"accept-encoding": "gzip"})

    assert response.headers["Content-Encoding"] == "gzip"
    assert json.loads(gzip.decompress(response.content)) == places
