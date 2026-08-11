"""
Shared in-memory state for the autonomous agent loop.
Trucks and drivers are now ONE entity (a truck IS the driver's vehicle) —
this is what lets the map show a truck actually traveling toward an
assigned order and arriving, instead of two disconnected simulations.

A real production system would use Redis/Postgres here instead of
in-process memory — fine for a single-instance demo, resets on restart.
"""

import time
from collections import deque
from threading import Lock

MAX_EVENTS = 60
_events = deque(maxlen=MAX_EVENTS)
_events_lock = Lock()

# Unified fleet: each truck is also the "driver" the assignment agent assigns.
fleet_vehicles = {
    "TRK-101": {"lat": 12.9716, "lon": 77.5946, "capacity_kg": 100, "available": True,
                "current_order_id": None, "reading": None,
                "assessment": {"status": "healthy", "alerts": []}},
    "TRK-102": {"lat": 12.9352, "lon": 77.6146, "capacity_kg": 60, "available": True,
                "current_order_id": None, "reading": None,
                "assessment": {"status": "healthy", "alerts": []}},
    "TRK-103": {"lat": 13.0350, "lon": 77.5970, "capacity_kg": 80, "available": True,
                "current_order_id": None, "reading": None,
                "assessment": {"status": "healthy", "alerts": []}},
}
fleet_lock = Lock()

# order_id -> {lat, lon, weight_kg, priority, driver_id, status,
#              start_lat, start_lon, eta_cycles_total, eta_cycles_left}
active_orders = {}
orders_lock = Lock()


def log_event(event_type: str, summary: str, details: dict | None = None):
    with _events_lock:
        _events.appendleft({
            "timestamp": time.time(),
            "type": event_type,
            "summary": summary,
            "details": details or {},
        })


def get_recent_events(limit: int = 30) -> list[dict]:
    with _events_lock:
        return list(_events)[:limit]
