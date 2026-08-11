"""
Logistics AI Agent — FastAPI backend
Exposes each agent as an endpoint. Run with:
    uvicorn backend.main:app --reload --port 8000
"""

import asyncio

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend import state
from backend.autonomous import autonomous_loop
from backend.agents.route_agent import get_optimized_route
from backend.agents.delay_agent import predict_delay, get_live_weather
from backend.agents.fleet_agent import assess_vehicle, simulate_reading
from backend.agents.assignment_agent import assign_deliveries

app = FastAPI(title="Logistics AI Agent API", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten this to your dashboard's real domain in production
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def start_autonomous_agents():
    asyncio.create_task(autonomous_loop())


@app.get("/events")
def get_events(limit: int = 30):
    """Live feed of everything the autonomous agents have done on their own."""
    return state.get_recent_events(limit)


@app.get("/fleet/status")
def fleet_status():
    """Current known status of the whole fleet, updated by the background agent."""
    with state.fleet_lock:
        return state.fleet_vehicles


@app.get("/orders/active")
def active_orders():
    """In-transit orders with live positions, for the map."""
    with state.orders_lock:
        return state.active_orders


# ---------- Route Optimization ----------
class RouteRequest(BaseModel):
    coordinates: list[tuple[float, float]]  # [(lon, lat), ...]


@app.post("/route")
def route(req: RouteRequest):
    try:
        return get_optimized_route(req.coordinates)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ---------- Delay Prediction ----------
class DelayRequest(BaseModel):
    distance_km: float
    hour_of_day: int
    day_of_week: int
    traffic_factor: float
    avg_speed_kmph: float
    lat: float | None = None   # if given, live weather is fetched
    lon: float | None = None
    weather_condition: str | None = None  # used if lat/lon not given


@app.post("/delay")
def delay(req: DelayRequest):
    weather = req.weather_condition or "clear"
    if req.lat is not None and req.lon is not None:
        weather = get_live_weather(req.lat, req.lon)

    return predict_delay(
        distance_km=req.distance_km,
        hour_of_day=req.hour_of_day,
        day_of_week=req.day_of_week,
        weather_condition=weather,
        traffic_factor=req.traffic_factor,
        avg_speed_kmph=req.avg_speed_kmph,
    ) | {"weather_used": weather}


# ---------- Fleet Monitoring ----------
class FleetRequest(BaseModel):
    engine_temp_c: float
    rpm: float
    fuel_level_pct: float
    mileage_since_service_km: float


@app.post("/fleet")
def fleet(req: FleetRequest):
    return assess_vehicle(**req.model_dump())


@app.get("/fleet/simulate")
def fleet_simulate():
    reading = simulate_reading()
    return {"reading": reading, "assessment": assess_vehicle(**reading)}


# ---------- Delivery Assignment ----------
class Driver(BaseModel):
    id: str
    lat: float
    lon: float
    capacity_kg: float
    available: bool = True


class Order(BaseModel):
    id: str
    lat: float
    lon: float
    weight_kg: float
    priority: int = 0


class AssignRequest(BaseModel):
    drivers: list[Driver]
    orders: list[Order]


@app.post("/assign")
def assign(req: AssignRequest):
    return assign_deliveries(
        [d.model_dump() for d in req.drivers],
        [o.model_dump() for o in req.orders],
    )


@app.get("/health")
def health():
    return {"status": "ok"}
