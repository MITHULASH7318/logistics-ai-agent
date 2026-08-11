"""
Delivery Assignment Agent
----------------------------
Greedy nearest-available-driver assignment. For each order (sorted by
priority, highest first) it picks the closest driver who has capacity left
and marks that capacity as used. This is a reasonable, explainable baseline
— a real production system would eventually upgrade this to a proper
vehicle-routing-problem (VRP) solver (e.g. Google OR-Tools), which is worth
naming as "future work" rather than pretending it's already built.
"""

import math


def _haversine_km(lat1, lon1, lat2, lon2) -> float:
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def assign_deliveries(drivers: list[dict], orders: list[dict]) -> list[dict]:
    """
    drivers: [{id, lat, lon, capacity_kg, available: bool}, ...]
    orders:  [{id, lat, lon, weight_kg, priority}, ...]  (higher priority = more urgent)
    """
    remaining_capacity = {d["id"]: d["capacity_kg"] for d in drivers if d.get("available", True)}
    driver_lookup = {d["id"]: d for d in drivers}

    assignments = []
    for order in sorted(orders, key=lambda o: -o.get("priority", 0)):
        candidates = [
            d_id for d_id, cap in remaining_capacity.items()
            if cap >= order["weight_kg"]
        ]
        if not candidates:
            assignments.append({"order_id": order["id"], "driver_id": None, "reason": "no capacity available"})
            continue

        best_driver = min(
            candidates,
            key=lambda d_id: _haversine_km(
                order["lat"], order["lon"],
                driver_lookup[d_id]["lat"], driver_lookup[d_id]["lon"],
            ),
        )
        distance_km = _haversine_km(
            order["lat"], order["lon"],
            driver_lookup[best_driver]["lat"], driver_lookup[best_driver]["lon"],
        )
        remaining_capacity[best_driver] -= order["weight_kg"]
        assignments.append({
            "order_id": order["id"],
            "driver_id": best_driver,
            "distance_km": round(distance_km, 2),
        })

    return assignments
