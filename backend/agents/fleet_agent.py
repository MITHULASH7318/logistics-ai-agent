"""
Fleet Monitoring Agent
------------------------
Rule-based maintenance risk scoring from vehicle telemetry.

Honest note: without real IoT/OBD hardware there's no live sensor feed to
monitor. This agent is designed to accept exactly the payload shape a real
OBD-II / telematics device would send, so swapping in real hardware later
means changing the data source, not this logic. Simulate readings for demo
purposes with the /fleet/simulate endpoint.
"""

import random

THRESHOLDS = {
    "engine_temp_c": {"warn": 100, "critical": 115},
    "rpm": {"warn": 4500, "critical": 5500},
    "fuel_level_pct": {"warn": 15, "critical": 5},   # low fuel, inverted logic
    "mileage_since_service_km": {"warn": 8000, "critical": 12000},
}


def assess_vehicle(engine_temp_c: float, rpm: float, fuel_level_pct: float,
                    mileage_since_service_km: float) -> dict:
    alerts = []

    if engine_temp_c >= THRESHOLDS["engine_temp_c"]["critical"]:
        alerts.append("CRITICAL: engine overheating")
    elif engine_temp_c >= THRESHOLDS["engine_temp_c"]["warn"]:
        alerts.append("WARNING: engine temperature elevated")

    if rpm >= THRESHOLDS["rpm"]["critical"]:
        alerts.append("CRITICAL: RPM dangerously high")
    elif rpm >= THRESHOLDS["rpm"]["warn"]:
        alerts.append("WARNING: RPM higher than normal")

    if fuel_level_pct <= THRESHOLDS["fuel_level_pct"]["critical"]:
        alerts.append("CRITICAL: fuel almost empty")
    elif fuel_level_pct <= THRESHOLDS["fuel_level_pct"]["warn"]:
        alerts.append("WARNING: fuel running low")

    if mileage_since_service_km >= THRESHOLDS["mileage_since_service_km"]["critical"]:
        alerts.append("CRITICAL: service overdue")
    elif mileage_since_service_km >= THRESHOLDS["mileage_since_service_km"]["warn"]:
        alerts.append("WARNING: service due soon")

    if any(a.startswith("CRITICAL") for a in alerts):
        status = "critical"
    elif alerts:
        status = "warning"
    else:
        status = "healthy"

    return {"status": status, "alerts": alerts}


def simulate_reading() -> dict:
    """Generates one plausible telemetry reading, for demo purposes only."""
    return {
        "engine_temp_c": round(random.uniform(70, 125), 1),
        "rpm": round(random.uniform(1500, 5800), 0),
        "fuel_level_pct": round(random.uniform(2, 100), 1),
        "mileage_since_service_km": round(random.uniform(0, 14000), 0),
    }
