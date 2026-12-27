import math
from datetime import datetime, timedelta

from django.utils import timezone
from rest_framework import serializers

from routing.services.corridor import HOURS, Heatmap
from routing.services.geo import haversine_miles, segment_miles
from routing.services.planner import AssessedCheckpoint, AssessedRoute, Plan, Trip
from routing.services.timezones import local_to_utc

MAX_LOAD_LB = 80_000
INTERVALS_MILES = (10, 25, 50)
MIN_TRIP_MILES = 0.5
# Lets a form that defaults to the current time be submitted a little later.
PAST_GRACE = timedelta(minutes=5)
# Far outside the forecast, and keeps date arithmetic away from the calendar's ends.
MAX_DAYS_AHEAD = timedelta(days=30)
TOO_FAR_AHEAD = "Departure is beyond the weather forecast. Choose an earlier date."
MAX_ROUTE_POINTS = 1000
# Bounds the work done for one heatmap. Three coast to coast routes are well under it.
MAX_TOTAL_MILES = 15_000


class FiniteFloatField(serializers.FloatField):
    def to_internal_value(self, data):
        value = super().to_internal_value(data)
        if not math.isfinite(value):
            self.fail("invalid")
        return value


class PlaceSerializer(serializers.Serializer):
    label = serializers.CharField(max_length=200)
    lat = FiniteFloatField(min_value=-90, max_value=90)
    lon = FiniteFloatField(min_value=-180, max_value=180)


class TripSerializer(serializers.Serializer):
    origin = PlaceSerializer()
    destination = PlaceSerializer()
    departure = serializers.CharField()
    load_lb = FiniteFloatField(max_value=MAX_LOAD_LB)
    interval_miles = serializers.ChoiceField(choices=INTERVALS_MILES)

    def validate_departure(self, value):
        try:
            departure = datetime.fromisoformat(value)
        except ValueError:
            departure = None
        if departure is None or departure.tzinfo:
            raise serializers.ValidationError(
                "Use the origin's local time, such as 2027-01-05T08:00."
            )
        return departure

    def validate_load_lb(self, value):
        if value <= 0:
            raise serializers.ValidationError("Load weight must be above zero.")
        return value

    def validate(self, data):
        origin = (data["origin"]["lon"], data["origin"]["lat"])
        destination = (data["destination"]["lon"], data["destination"]["lat"])
        if haversine_miles(origin, destination) < MIN_TRIP_MILES:
            raise serializers.ValidationError(
                "Origin and destination must be different places."
            )

        # Checked before converting, which overflows at the ends of the calendar.
        today = timezone.now().replace(tzinfo=None)
        if data["departure"] < today - timedelta(days=2):
            raise serializers.ValidationError("Departure is in the past.")
        if data["departure"] > today + MAX_DAYS_AHEAD:
            raise serializers.ValidationError(TOO_FAR_AHEAD)
        departure = local_to_utc(data["departure"], origin[1], origin[0])
        if departure < timezone.now() - PAST_GRACE:
            raise serializers.ValidationError("Departure is in the past.")

        return Trip(
            origin=origin,
            destination=destination,
            departure_utc=departure,
            load_lb=data["load_lb"],
            interval_miles=data["interval_miles"],
        )


class HeatmapSerializer(serializers.Serializer):
    departure_utc = serializers.DateTimeField()
    routes = serializers.ListField(
        child=serializers.ListField(
            child=serializers.ListField(
                child=FiniteFloatField(), min_length=2, max_length=2
            ),
            min_length=2,
            max_length=MAX_ROUTE_POINTS,
        ),
        min_length=1,
        max_length=3,
    )

    def validate_departure_utc(self, value):
        if value < timezone.now() - timedelta(days=1):
            raise serializers.ValidationError("Departure is in the past.")
        if value > timezone.now() + MAX_DAYS_AHEAD:
            raise serializers.ValidationError(TOO_FAR_AHEAD)
        return value

    def validate_routes(self, routes):
        for route in routes:
            if any(abs(lon) > 180 or abs(lat) > 85 for lon, lat in route):
                raise serializers.ValidationError("Coordinates are out of range.")
        total = sum(sum(segment_miles(route)) for route in routes)
        if total > MAX_TOTAL_MILES:
            raise serializers.ValidationError("The routes are too long.")
        return routes


def heatmap_payload(heatmap: Heatmap) -> dict:
    return {
        "hours": list(HOURS),
        "points": heatmap.points,
        "wind": heatmap.wind,
        "rain": heatmap.rain,
        "snow": heatmap.snow,
    }


def plan_payload(plan: Plan) -> dict:
    return {
        "provider": plan.provider,
        "departure_utc": _utc(plan.departure_utc),
        "recommended_route_id": plan.routes[0].id,
        "travel_advised": plan.travel_advised,
        "reason": plan.reason,
        "notices": plan.notices,
        "routes": [
            _route_payload(route, rank)
            for rank, route in enumerate(plan.routes, start=1)
        ],
    }


def _route_payload(route: AssessedRoute, rank: int) -> dict:
    summary = route.summary
    return {
        "id": route.id,
        "rank": rank,
        "distance_miles": round(route.line.distance_miles, 1),
        "duration_s": round(route.duration_s),
        "geometry": [[round(lon, 5), round(lat, 5)] for lon, lat in route.line.points],
        "summary": {
            "miles_by_level": {
                level.name.lower(): round(miles, 1)
                for level, miles in summary.miles_by_level.items()
            },
            "average_risk": round(summary.average_risk, 2),
            "max_level": summary.max_level.name.lower(),
        },
        "checkpoints": [_checkpoint_payload(c) for c in route.checkpoints],
    }


def _checkpoint_payload(assessed: AssessedCheckpoint) -> dict:
    checkpoint, conditions = assessed.checkpoint, assessed.conditions
    return {
        "mile": round(checkpoint.mile, 1),
        "lat": round(checkpoint.lat, 5),
        "lon": round(checkpoint.lon, 5),
        "eta_utc": _utc(checkpoint.eta_utc),
        "timezone": assessed.timezone,
        "wind_mph": round(conditions.wind_mph, 2),
        "gust_mph": round(conditions.gust_mph, 2),
        "rain_in_hr": round(conditions.rain_in_hr, 3),
        "snow_in_hr": round(conditions.snow_in_hr, 3),
        "level": assessed.level.name.lower(),
        "cause": assessed.risk.cause,
        "load_adjusted": assessed.risk.load_adjusted,
    }


def _utc(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")
