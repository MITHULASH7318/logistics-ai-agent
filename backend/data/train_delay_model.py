"""
Trains a RandomForestRegressor on the synthetic trip data to predict
delivery delay in minutes. Saves the fitted model + encoder to disk.

Run this AFTER generate_synthetic_data.py.
"""

import pandas as pd
import joblib
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline

df = pd.read_csv("backend/data/synthetic_trips.csv")

FEATURES = ["distance_km", "hour_of_day", "day_of_week",
            "weather_condition", "traffic_factor", "avg_speed_kmph", "is_rush_hour"]
TARGET = "delay_minutes"

X = df[FEATURES]
y = df[TARGET]

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

preprocessor = ColumnTransformer([
    ("weather_ohe", OneHotEncoder(handle_unknown="ignore"), ["weather_condition"]),
], remainder="passthrough")

model = Pipeline([
    ("preprocess", preprocessor),
    ("rf", RandomForestRegressor(n_estimators=200, max_depth=10, random_state=42)),
])

model.fit(X_train, y_train)
preds = model.predict(X_test)
mae = mean_absolute_error(y_test, preds)
print(f"Test MAE: {mae:.2f} minutes")

joblib.dump(model, "backend/data/delay_model.joblib")
print("Saved model -> backend/data/delay_model.joblib")
