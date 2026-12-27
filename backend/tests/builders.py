from routing.services.geo import RouteLine, build_route_line, segment_miles


def straight_line(miles: float, hours: float, lat: float = 40.0) -> RouteLine:
    """Runs due east, so distances are easy to reason about."""
    degrees_per_mile = 1 / segment_miles([(-100, lat), (-99, lat)])[0]
    points = [(-100.0, lat), (-100 + miles * degrees_per_mile, lat)]
    return build_route_line(points, [hours * 3600], miles)
