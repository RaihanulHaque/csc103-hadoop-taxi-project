"""
Task A: Supplementary Dataset Generator (NYC Hourly Weather & Driver Shifts)
Generates 759 hourly records (minimum required: 500) covering the exact
timestamp span of nyc_taxi_sample.csv (2026-01-01 00:00 through 2026-02-01 14:00).
"""
import os
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

np.random.seed(103)

start_dt = datetime(2026, 1, 1, 0, 0, 0)
end_dt = datetime(2026, 2, 1, 14, 0, 0)

hours = []
cur = start_dt
while cur <= end_dt:
    hours.append(cur)
    cur += timedelta(hours=1)

def get_driver_shift(hour: int) -> str:
    if 0 <= hour <= 5:
        return "Overnight"
    elif 6 <= hour <= 10:
        return "Morning Rush"
    elif 11 <= hour <= 15:
        return "Midday"
    elif 16 <= hour <= 20:
        return "Evening Rush"
    else:
        return "Late Night"

def get_surge_index(hour: int, is_weekend: int, condition: str) -> float:
    base = 1.0
    if not is_weekend and hour in (7, 8, 9, 17, 18, 19):
        base += 0.35
    elif is_weekend and hour in (20, 21, 22, 23, 0, 1):
        base += 0.30
    if condition in ("Snow", "Freezing Rain"):
        base += 0.40
    elif condition == "Rain":
        base += 0.20
    return round(base, 2)

# Realistic January NYC weather regime transitions (Markov-like daily blocks + hourly variation)
conditions_pool = ["Clear", "Cloudy", "Rain", "Snow", "Freezing Rain"]
probs = [0.38, 0.30, 0.14, 0.13, 0.05]

rows = []
day_base_temp = 33.0
current_condition = "Clear"

for idx, dt in enumerate(hours):
    if idx % 6 == 0:
        # Update synoptic weather every 6 hours for realistic persistence
        current_condition = np.random.choice(conditions_pool, p=probs)
        day_base_temp = float(np.clip(33.0 + np.random.normal(0, 6.5), 14.0, 50.0))

    # Diurnal temperature curve (coldest ~5am, warmest ~3pm)
    diurnal = -4.0 * np.cos((dt.hour - 3) * np.pi / 12.0)
    temp_f = round(day_base_temp + diurnal + np.random.normal(0, 1.0), 1)

    # Keep weather condition physically consistent with temperature
    condition = current_condition
    if condition == "Rain" and temp_f <= 31.0:
        condition = "Freezing Rain"
    elif condition in ("Snow", "Freezing Rain") and temp_f >= 38.0:
        condition = "Rain"

    if condition == "Clear":
        precip = 0.0
    elif condition == "Cloudy":
        precip = round(float(np.random.choice([0.0, 0.01], p=[0.85, 0.15])), 2)
    elif condition == "Rain":
        precip = round(float(np.random.uniform(0.05, 0.35)), 2)
    elif condition == "Snow":
        precip = round(float(np.random.uniform(0.08, 0.45)), 2)
    else:  # Freezing Rain
        precip = round(float(np.random.uniform(0.05, 0.25)), 2)

    day_name = dt.strftime("%A")
    is_weekend = 1 if dt.weekday() >= 5 else 0
    shift = get_driver_shift(dt.hour)
    surge = get_surge_index(dt.hour, is_weekend, condition)

    rows.append({
        "date_hour": dt.strftime("%Y-%m-%d %H"),
        "weather_date": dt.strftime("%Y-%m-%d"),
        "hour_of_day": dt.hour,
        "day_of_week": day_name,
        "is_weekend": is_weekend,
        "driver_shift": shift,
        "weather_condition": condition,
        "temp_fahrenheit": temp_f,
        "precipitation_in": precip,
        "surge_zone_index": surge,
    })

df = pd.DataFrame(rows)
out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
os.makedirs(out_dir, exist_ok=True)
out_path = os.path.join(out_dir, "nyc_hourly_weather_shifts.csv")
df.to_csv(out_path, index=False)
print(f"Successfully generated '{out_path}' with {len(df)} rows.")
print(df["weather_condition"].value_counts().to_string())
