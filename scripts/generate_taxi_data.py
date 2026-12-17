import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

np.random.seed(42)
total_rows = 101000

vendors = np.random.choice([1, 2], size=total_rows)
base_time = datetime(2026, 1, 1)
pickups = [(base_time + timedelta(minutes=int(i * 0.45))).strftime('%Y-%m-%d %H:%M:%S') for i in range(total_rows)]
dropoffs = [(base_time + timedelta(minutes=int(i * 0.45 + 15))).strftime('%Y-%m-%d %H:%M:%S') for i in range(total_rows)]

passengers = np.random.choice([1, 2, 4], size=total_rows, p=[0.8, 0.15, 0.05]).astype(str)
null_indices = np.random.choice(total_rows, 500, replace=False)
for idx in null_indices:
    passengers[idx] = ""

distances = np.round(np.random.uniform(0.5, 15.0, size=total_rows), 2)
zero_distance_indices = np.random.choice(total_rows, 100, replace=False)
for idx in zero_distance_indices:
    distances[idx] = 0.0

fares = np.round(2.50 + (distances * 2.50), 2)
tips = np.round(np.where(np.random.rand(total_rows) > 0.4, fares * 0.15, 0.0), 2)
totals = np.round(fares + tips + 0.50, 2)

negative_indices = np.random.choice(total_rows, 50, replace=False)
for idx in negative_indices:
    totals[idx] = -10.0

df = pd.DataFrame({
    'vendor_id': vendors,
    'pickup_datetime': pickups,
    'dropoff_datetime': dropoffs,
    'passenger_count': passengers,
    'trip_distance': distances,
    'fare_amount': fares,
    'tip_amount': tips,
    'total_amount': totals
})

out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
os.makedirs(out_dir, exist_ok=True)
out_path = os.path.join(out_dir, 'nyc_taxi_sample.csv')
df.to_csv(out_path, index=False)
print(f"Successfully generated '{out_path}' with {len(df)} rows.")
print(f"Time range: {pickups[0]} to {pickups[-1]}")
