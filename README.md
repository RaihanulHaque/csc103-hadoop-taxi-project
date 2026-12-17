# CSC 103 Final Project: Big Data & Exploratory Data Analysis Pipeline (Hadoop, Hive & Python)

This repository contains the complete end-to-end implementation of **both components** of the CSC 103 Final Project on the 101,000-row simulated NYC Taxi dataset (`data/nyc_taxi_sample.csv`):

1. **Part A — Big Data Analysis Pipeline with Apache Hadoop (HDFS), Apache Hive & Excel**
2. **Part B — Exploratory Data Analysis (EDA) Pipeline with Python (Pandas, NumPy, SciPy, Matplotlib & Seaborn)**

---

## Repository Structure

```text
csc103_hadoop_taxi_project/
├── data/
│   ├── nyc_taxi_sample.csv                # 101,000-row primary dataset (seed=42)
│   └── nyc_hourly_weather_shifts.csv      # 759-row Task A supplementary dataset (>= 500 required)
├── docker-compose.yml                     # Native ARM64 Hadoop HDFS + Apache Hive 4.0.0 stack
├── hadoop-conf/                           # core-site.xml & hdfs-site.xml
├── hive/
│   ├── 01_baseline_setup.hql              # External ny_taxi_raw & cleaned ny_taxi_clean tables
│   ├── 02_guided_queries.hql              # Guided Queries 1-3
│   ├── 03_extension_task_a.hql            # Task A external table & multi-table INNER JOIN
│   ├── 04_extension_task_b.hql            # Task B combined compound hypothesis queries
│   ├── 04a_hypothesis1.hql                # Task B Hypothesis 1 (CTE + Nested CASE + Window RANK/SUM)
│   └── 04b_hypothesis2.hql                # Task B Hypothesis 2 (Benchmark Subquery + DENSE_RANK/AVG)
├── notebooks/
│   └── csc103_eda_pipeline.ipynb          # Executed Jupyter Notebook (Milestones 1-4 + Extensions)
├── scripts/
│   ├── generate_taxi_data.py              # Primary 101k-row dataset generator
│   ├── generate_weather_shifts.py         # Task A 759-row weather & driver shifts generator
│   ├── build_excel_dashboard.py           # Excel workbook + embedded charts generator
│   ├── run_eda_pipeline.py                # Standalone Python EDA pipeline (Milestones 1-4 + Extensions)
│   └── build_notebook.py                  # Programmatic notebook builder & executor
└── outputs/
    ├── csc103_taxi_analysis.xlsx          # 7-sheet Excel workbook with embedded Bar & Line charts
    ├── taxi_results.txt                   # Exported hourly pickup counts
    ├── *.tsv                              # Clean TSV exports for all Hive queries
    ├── python_eda_summary.json            # Statistical summary from Python EDA
    └── charts/                            # 5 high-DPI Matplotlib & Seaborn PNG charts
```

---

## Part A: Big Data Analysis Pipeline with Hadoop & Hive

### Environment (macOS via Docker)
- **HDFS NameNode** (`csc103-namenode`): `hdfs://namenode:9000` (Web UI: `http://localhost:9870`)
- **HDFS DataNode** (`csc103-datanode`): Web UI `http://localhost:9864`
- **Apache HiveServer2** (`csc103-hive`): `jdbc:hive2://localhost:10000` (Web UI: `http://localhost:10002`)

### Guided Baseline Pipeline (Steps 1–5)
- **HDFS Ingestion:** Uploaded `nyc_taxi_sample.csv` (101,000 rows) to `/user/student/taxi_project/raw_data/`.
- **Data Cleaning (`ny_taxi_raw` → `ny_taxi_clean`):** `101,000` raw rows → **`100,350` clean rows** (650 anomalies removed: 500 null `passenger_count`, 100 zero `trip_distance`, 50 negative `total_amount`).
- **Guided Queries 1–3:**
  - **Q1 (Passenger Trends):** Solo = 80,130 trips (\$1.98 avg tip); Pair = 15,291 (\$1.98); Group of 4 = 4,929 (\$1.99).
  - **Q2 (Peak Hours):** Pickups range from 4,104 to 4,267/hr, peaking at Hour 0 (4,267) and Hour 12 (4,260).
  - **Q3 (High-Value Routes):** All 24 hours exceed \$20.00 avg fare, peaking at Hours 4 & 11 (\$22.23).
- **Excel Output:** Exported `outputs/taxi_results.txt` and generated `outputs/csc103_taxi_analysis.xlsx` with 7 formatted sheets and embedded Bar & Line charts.

### Independent Extension (Task A & Task B)
- **Task A (Supplementary Dataset & Multi-Table JOIN):** Generated `nyc_hourly_weather_shifts.csv` (**759 records ≥ 500**), uploaded to HDFS `/user/student/taxi_project/weather_data/`, exposed as external Hive table `nyc_weather_shifts`, and joined via `INNER JOIN` on `DATE_FORMAT(t.pickup_time, 'yyyy-MM-dd HH') = w.date_hour` with **100% match coverage (100,350 / 100,350 trips)**.
- **Task B (Two Original Hypotheses & Compound HiveQL):**
  1. **Hypothesis 1 (Winter Weather & Peak Shift Surge Revenue):** Uses CTE, nested `CASE`, `HAVING`, and `RANK()` / `SUM() OVER (PARTITION BY weather_severity)`. **Severe Winter — Evening Rush** averages **\$38.57/trip** (+57.7% over Dry Midday at \$24.46), with Evening Rush #1 and Morning Rush #2 in every weather tier.
  2. **Hypothesis 2 (Weekend/Group Tipping & Distance Tiers vs. Global Baseline):** Uses global benchmark subquery, nested `CASE`, `HAVING`, and `DENSE_RANK()` / `AVG() OVER (PARTITION BY day_type)`. Long trips (`10+ mi`) average **\$37.29–\$37.38** vs. Short trips (`<5 mi`) at **\$10.39–\$10.79**, while tip % stays tightly clustered near the **9.03%** global baseline (8.68%–9.29%).

---

## Part B: Exploratory Data Analysis Pipeline with Python

Implemented in both an executed Jupyter Notebook ([notebooks/csc103_eda_pipeline.ipynb](notebooks/csc103_eda_pipeline.ipynb)) and a standalone script ([scripts/run_eda_pipeline.py](scripts/run_eda_pipeline.py)) using **Pandas, NumPy, SciPy, Matplotlib, and Seaborn**:

- **Milestone 1 (Structural Profiling):** Programmatic ingestion into Pandas with `.shape` `(101000, 8)`, `.info()`, `.describe()`, missing-value audit (`500` null `passenger_count`), and monotonic index verification.
- **Milestone 2 (Automated Data Cleansing):** Zero manual edits; NumPy boolean masking + `pd.to_datetime(..., datetime64[ns])` removes 650 anomalies → `100,350` clean rows with engineered temporal & tip features.
- **Milestone 3 (Analytical Core Aggregations):** `.groupby()` + `.mean()`/`.count()`/`.sum()`, slice threshold filtering (`avg_fare > 20.0`), and `.sort_values().head(10)` rankings.
- **Milestone 4 (Presentation Visualizations):** High-DPI Matplotlib & Seaborn charts with titles, axis labels, and legends:
  - ![Daily Volume & Revenue Timeline](outputs/charts/01_daily_volume_revenue_timeline.png)
  - ![Passenger Trends Bar Charts](outputs/charts/02_passenger_trends_bar.png)
  - ![Hourly Pickup & Fare Trends](outputs/charts/03_hourly_pickup_and_fare_trends.png)
- **Section 3 (Independent Student Extensions — Statistical Validation):**
  1. **Vendor & Passenger Group Tipping Behavior:** Welch's t-test (Vendor 1 vs. 2 tip %: `t = -0.2650, p = 0.7910`) and One-Way ANOVA across passenger counts (`F = 0.1305, p = 0.8776`) prove tipping propensity is statistically invariant (~9.0% avg tip, ~60% tip incidence).
     - ![Hypothesis 1 Vendor & Passenger Tips](outputs/charts/04_ext_hypothesis1_vendor_passenger_tips.png)
  2. **Distance Elasticity & Winter Weather Rush-Shift Surge Premium:** Pearson correlation confirms exact linear fare scaling (`r = 1.0000, p < 1e-300`) and strong tip scaling (`r = 0.4721, p < 1e-300`), while Welch's t-test confirms a highly significant surge-adjusted revenue premium for Severe Winter Rush (`$37.97`) vs. Dry Off-Peak (`$24.92`) (`t = 57.14, p < 1e-300`).
     - ![Hypothesis 2 Distance & Weather Surge](outputs/charts/05_ext_hypothesis2_weather_distance_trends.png)

---

## How to Run Locally (Conda `ML` + Docker)

```bash
# 1. Generate primary & supplementary datasets
conda run -n ML python scripts/generate_taxi_data.py
conda run -n ML python scripts/generate_weather_shifts.py

# 2. Run Python EDA pipeline & generate Matplotlib/Seaborn charts
conda run -n ML python scripts/run_eda_pipeline.py

# 3. Start Hadoop HDFS + Apache Hive 4.0.0 in Docker
docker compose up -d

# 4. Stop containers when done
docker compose down
```
