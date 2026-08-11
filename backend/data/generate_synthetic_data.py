"""
Generates synthetic historical trip data to train the Delay Prediction model.

Why synthetic: there is no real fleet generating this data yet. The features
and relationships below are built to be *directionally realistic* (bad
weather + long distance + rush hour = more delay) so the model learns a
sensible pattern, not just noise. Be upfront about this being simulated
data in your README / interviews — don't claim it's real telemetry.
"""

import numpy as np
import pandas as pd

np.random.seed(42)
N = 8000

distance_km = np.random.uniform(2, 120, N)
hour_of_day = np.random.randint(0, 24, N)
day_of_week = np.random.randint(0, 7, N)  # 0=Mon
weather_condition = np.random.choice(
    ["clear", "rain", "storm", "fog"], N, p=[0.6, 0.25, 0.1, 0.05]
)
traffic_factor = np.random.uniform(0.8, 2.5, N)  # 1 = free flow, >1.5 = congested
avg_speed_kmph = np.clip(np.random.normal(35, 10, N), 8, 80)

is_rush_hour = np.isin(hour_of_day, [8, 9, 18, 19, 20]).astype(int)
weather_penalty = pd.Series(weather_condition).map(
    {"clear": 0, "rain": 8, "storm": 20, "fog": 12}
).values

# Base delay (minutes) driven by realistic factors + noise
base_delay = (
    distance_km * 0.15
    + (traffic_factor - 1) * 18
    + is_rush_hour * 10
    + weather_penalty
    - (avg_speed_kmph - 35) * 0.3
)
noise = np.random.normal(0, 6, N)
delay_minutes = np.clip(base_delay + noise, 0, None)

df = pd.DataFrame({
    "distance_km": distance_km,
    "hour_of_day": hour_of_day,
    "day_of_week": day_of_week,
    "weather_condition": weather_condition,
    "traffic_factor": traffic_factor,
    "avg_speed_kmph": avg_speed_kmph,
    "is_rush_hour": is_rush_hour,
    "delay_minutes": delay_minutes,
})

df.to_csv("backend/data/synthetic_trips.csv", index=False)
print(f"Generated {len(df)} rows -> backend/data/synthetic_trips.csv")
