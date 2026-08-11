"""
Route Optimization Agent
-------------------------
Calls a real routing engine (OSRM public server, free, no key needed) to get
the best road route between an origin, destination, and optional waypoints.
Also computes a simple fuel-cost estimate from distance.

Swap OSRM_BASE_URL for OpenRouteService if you register a free API key later
(ORS gives you higher rate limits and traffic-aware routing in some plans).
"""

import requests

OSRM_BASE_URL = "http://router.project-osrm.org/route/v1/driving"

# Rough defaults — override per vehicle in a real deployment
DEFAULT_FUEL_EFFICIENCY_KM_PER_L = 6.5   # typical loaded delivery truck
DEFAULT_FUEL_PRICE_PER_L = 100.0         # INR/litre, change to your market


def get_optimized_route(coordinates: list[tuple[float, float]],
                         fuel_efficiency_km_per_l: float = DEFAULT_FUEL_EFFICIENCY_KM_PER_L,
                         fuel_price_per_l: float = DEFAULT_FUEL_PRICE_PER_L) -> dict:
    """
    coordinates: list of (lon, lat) tuples, in visiting order.
                 Minimum 2: [origin, destination]. Extra points = waypoints.
    """
    if len(coordinates) < 2:
        raise ValueError("Need at least an origin and a destination")

    coord_str = ";".join(f"{lon},{lat}" for lon, lat in coordinates)
    url = f"{OSRM_BASE_URL}/{coord_str}"
    params = {
        "overview": "full",
        "geometries": "geojson",
        "steps": "false",
    }

    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    if data.get("code") != "Ok" or not data.get("routes"):
        raise RuntimeError(f"OSRM could not find a route: {data.get('code')}")

    route = data["routes"][0]
    distance_km = route["distance"] / 1000
    duration_min = route["duration"] / 60
    fuel_liters = distance_km / fuel_efficiency_km_per_l
    fuel_cost = fuel_liters * fuel_price_per_l

    return {
        "distance_km": round(distance_km, 2),
        "estimated_duration_min": round(duration_min, 1),
        "estimated_fuel_liters": round(fuel_liters, 2),
        "estimated_fuel_cost": round(fuel_cost, 2),
        "geometry": route["geometry"],  # GeoJSON LineString, for plotting on a map
    }


if __name__ == "__main__":
    # Bangalore MG Road -> Bangalore Airport, as a smoke test
    result = get_optimized_route([(77.6086, 12.9757), (77.7066, 13.1986)])
    print(result)
