from math import atan2, cos, degrees, radians, sin, sqrt


def distance_and_bearing(origin: dict, target: dict) -> tuple[float, float]:
    lat1, lat2 = radians(origin["latitude"]), radians(target["latitude"])
    dlat = lat2 - lat1
    dlon = radians(target["longitude"] - origin["longitude"])
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    distance = 6371008.8 * 2 * atan2(sqrt(min(1, a)), sqrt(max(0, 1 - a)))
    bearing = (
        degrees(
            atan2(sin(dlon) * cos(lat2), cos(lat1) * sin(lat2) - sin(lat1) * cos(lat2) * cos(dlon))
        )
        % 360
    )
    return distance, bearing
