"""
Autonomous agent loop.
Every cycle it:
  1. Simulates a new order -> Assignment Agent assigns an AVAILABLE truck
  2. Delay Agent predicts risk for that trip
  3. Every truck currently carrying an order moves one step closer to it
     (real interpolation, so the map shows actual travel) — on arrival,
     the order is marked delivered, the truck freed, and Notification
     Agent (if configured) emails automatically
  4. Fleet Agent checks a random truck's health
  5. Coordinator (LLM, if configured) decides an action

Honest note: trigger events (new orders, telemetry, "arrival") are
simulated — there's no real order system or GPS feed wired in yet.
"""

import asyncio
import random
import time

from backend import state
from backend.agents.delay_agent import predict_delay
from backend.agents.fleet_agent import assess_vehicle, simulate_reading
from backend.agents.assignment_agent import assign_deliveries
from backend.agents.coordinator_agent import decide as coordinator_decide, is_configured as coordinator_configured
from backend.agents.notification_agent import send_delivery_email, is_configured as email_configured

LOOP_INTERVAL_SECONDS = 8


def _fake_new_order(order_id: str) -> dict:
    return {
        "id": order_id,
        "lat": round(12.90 + random.uniform(0, 0.15), 4),
        "lon": round(77.55 + random.uniform(0, 0.15), 4),
        "weight_kg": random.randint(10, 70),
        "priority": random.randint(1, 3),
    }


def _available_trucks_as_drivers() -> list[dict]:
    with state.fleet_lock:
        return [
            {"id": tid, "lat": t["lat"], "lon": t["lon"], "capacity_kg": t["capacity_kg"], "available": t["available"]}
            for tid, t in state.fleet_vehicles.items()
        ]


def _advance_active_orders():
    """Moves every truck carrying an order one step closer to it (real
    interpolation between start and destination). Fires the Notification
    Agent automatically when a truck arrives."""
    with state.orders_lock, state.fleet_lock:
        delivered = []
        for order_id, order in state.active_orders.items():
            order["eta_cycles_left"] -= 1
            truck = state.fleet_vehicles[order["driver_id"]]
            progress = 1 - (order["eta_cycles_left"] / order["eta_cycles_total"])
            progress = min(max(progress, 0), 1)

            if order["eta_cycles_left"] <= 0:
                truck["lat"], truck["lon"] = order["lat"], order["lon"]  # snap to exact arrival point
                delivered.append(order_id)
            else:
                truck["lat"] = round(order["start_lat"] + (order["lat"] - order["start_lat"]) * progress, 5)
                truck["lon"] = round(order["start_lon"] + (order["lon"] - order["start_lon"]) * progress, 5)

        for order_id in delivered:
            order = state.active_orders.pop(order_id)
            driver_id = order["driver_id"]
            state.fleet_vehicles[driver_id]["available"] = True
            state.fleet_vehicles[driver_id]["current_order_id"] = None
            state.log_event(
                "order_delivered",
                f"Order {order_id} delivered by {driver_id} — truck has arrived",
                {"order_id": order_id, "driver_id": driver_id},
            )
            if email_configured():
                result = send_delivery_email(order_id, driver_id)
                if result["sent"]:
                    state.log_event("email_sent", f"Delivery confirmation emailed for order {order_id}", result)


async def autonomous_loop():
    counter = 0
    while True:
        await asyncio.sleep(LOOP_INTERVAL_SECONDS)
        counter += 1

        _advance_active_orders()

        # --- Agent 1: a new order arrives -> Assignment Agent picks an available truck
        order = _fake_new_order(f"O{counter}")
        drivers = _available_trucks_as_drivers()
        assignment = assign_deliveries(drivers, [order])[0]
        driver_id = assignment["driver_id"]
        driver_txt = driver_id or "UNASSIGNED (fleet fully busy)"
        state.log_event(
            "order_assigned",
            f"New order {order['id']} ({order['weight_kg']}kg, priority {order['priority']}) -> {driver_txt}",
            {"order": order, "assignment": assignment},
        )
        if driver_id:
            with state.fleet_lock:
                truck = state.fleet_vehicles[driver_id]
                start_lat, start_lon = truck["lat"], truck["lon"]
                truck["available"] = False
                truck["current_order_id"] = order["id"]
            eta = random.randint(2, 5)
            with state.orders_lock:
                state.active_orders[order["id"]] = {
                    **order, "driver_id": driver_id, "status": "in_transit",
                    "start_lat": start_lat, "start_lon": start_lon,
                    "eta_cycles_total": eta, "eta_cycles_left": eta,
                }

        # --- Agent 2: Delay Agent predicts risk for that trip automatically
        now = time.localtime()
        delay_result = predict_delay(
            distance_km=round(random.uniform(3, 40), 1),
            hour_of_day=now.tm_hour,
            day_of_week=now.tm_wday,
            weather_condition=random.choice(["clear", "clear", "rain", "storm", "fog"]),
            traffic_factor=round(random.uniform(0.9, 2.2), 2),
            avg_speed_kmph=round(random.uniform(15, 55), 1),
        )
        state.log_event(
            "delay_predicted",
            f"Order {order['id']} delay risk: {delay_result['risk_level'].upper()} "
            f"(~{delay_result['predicted_delay_minutes']} min)",
            delay_result,
        )

        # --- Agent 3: Fleet Agent checks a vehicle automatically, raises alerts on its own
        vehicle_id = random.choice(list(state.fleet_vehicles.keys()))
        reading = simulate_reading()
        assessment = assess_vehicle(**reading)
        with state.fleet_lock:
            state.fleet_vehicles[vehicle_id]["reading"] = reading
            state.fleet_vehicles[vehicle_id]["assessment"] = assessment

        fleet_alert_event = None
        if assessment["status"] != "healthy":
            fleet_alert_event = {"type": "fleet_alert", "details": {"vehicle_id": vehicle_id, "reading": reading, "alerts": assessment["alerts"]}}
            state.log_event(
                "fleet_alert",
                f"{vehicle_id}: {assessment['status'].upper()} — {'; '.join(assessment['alerts'])}",
                fleet_alert_event["details"],
            )

        # --- Agent 4: Coordinator (real LLM) reasons about the situation and decides an action
        if coordinator_configured():
            order_event = {"type": "order_assigned", "details": {"order": order, "assignment": assignment}}
            delay_event = {"type": "delay_predicted", "details": delay_result}
            decision = coordinator_decide(order_event, delay_event, fleet_alert_event)
            if decision.get("method") == "llm_groq":
                state.log_event(
                    "coordinator_decision",
                    f"AI dispatcher: {decision['action'].replace('_', ' ')} — {decision['reasoning']}",
                    decision,
                )
