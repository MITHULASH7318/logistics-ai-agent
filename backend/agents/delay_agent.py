"""
Delay Prediction Agent
------------------------
Loads the trained model (see backend/data/train_delay_model.py) and predicts
delivery delay in minutes given trip conditions. Falls back to a simple
heuristic if the model file isn't present, so the API never hard-fails.
"""

import os
import joblib
import pandas as pd
import requests

MODEL_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "delay_model.joblib")
_model = None

WEATHER_CODE_MAP = {  # Open-Meteo weathercode -> our simplified categories
    0: "clear", 1: "clear", 2: "clear",
    3: "clear",
    45: "fog", 48: "fog",
    51: "rain", 53: "rain", 55: "rain", 61: "rain", 63: "rain", 65: "rain",
    80: "rain", 81: "rain", 82: "storm",
    95: "storm", 96: "storm", 99: "storm",
}


def _load_model():
    global _model
    if _model is None and os.path.exists(MODEL_PATH):
        _model = joblib.load(MODEL_PATH)
    return _model


def get_live_weather(lat: float, lon: float) -> str:
    """Free, no-key weather lookup via Open-Meteo. Returns a simplified condition."""
    try:
        resp = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={"latitude": lat, "longitude": lon, "current_weather": "true"},
            timeout=10,
        )
        resp.raise_for_status()
        code = resp.json()["current_weather"]["weathercode"]
        return WEATHER_CODE_MAP.get(code, "clear")
    except Exception:
        return "clear"  # safe fallback, never crash the request


def predict_delay(distance_km: float, hour_of_day: int, day_of_week: int,
                   weather_condition: str, traffic_factor: float,
                   avg_speed_kmph: float) -> dict:
    is_rush_hour = int(hour_of_day in (8, 9, 18, 19, 20))
    model = _load_model()

    if model is not None:
        row = pd.DataFrame([{
            "distance_km": distance_km,
            "hour_of_day": hour_of_day,
            "day_of_week": day_of_week,
            "weather_condition": weather_condition,
            "traffic_factor": traffic_factor,
            "avg_speed_kmph": avg_speed_kmph,
            "is_rush_hour": is_rush_hour,
        }])
        delay_minutes = float(model.predict(row)[0])
        method = "trained_model"
    else:
        # Heuristic fallback (same formula shape used to generate training data)
        weather_penalty = {"clear": 0, "rain": 8, "storm": 20, "fog": 12}.get(weather_condition, 0)
        delay_minutes = max(
            0.0,
            distance_km * 0.15
            + (traffic_factor - 1) * 18
            + is_rush_hour * 10
            + weather_penalty
            - (avg_speed_kmph - 35) * 0.3,
        )
        method = "heuristic_fallback"

    risk = "low" if delay_minutes < 10 else "medium" if delay_minutes < 25 else "high"
    return {
        "predicted_delay_minutes": round(delay_minutes, 1),
        "risk_level": risk,
        "method": method,
    }
