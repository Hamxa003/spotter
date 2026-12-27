from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from routing.clients import geocoder, routing_providers, weather_client
from routing.serializers import (
    HeatmapSerializer,
    TripSerializer,
    heatmap_payload,
    plan_payload,
)
from routing.services.corridor import build_heatmap
from routing.services.planner import plan_trip

MIN_QUERY_LENGTH = 2


@api_view(["GET"])
def health(request):
    return Response({"status": "ok"})


@api_view(["GET"])
def geocode(request):
    query = request.query_params.get("q", "").strip()
    if not MIN_QUERY_LENGTH <= len(query) <= 200:
        raise ValidationError({"q": "Type between 2 and 200 characters."})
    return Response(geocoder().search(query))


@api_view(["POST"])
def plan(request):
    serializer = TripSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    result = plan_trip(
        serializer.validated_data,
        routing_providers(),
        weather_client(),
        timezone.now(),
    )
    return Response(plan_payload(result))


@api_view(["POST"])
def heatmap(request):
    serializer = HeatmapSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    result = build_heatmap(
        serializer.validated_data["routes"],
        serializer.validated_data["departure_utc"],
        timezone.now(),
        weather_client(),
    )
    return Response(heatmap_payload(result))
