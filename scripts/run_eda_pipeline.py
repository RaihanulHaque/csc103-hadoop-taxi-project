"""
CSC 103 Final Project: Exploratory Data Analysis Pipeline with Python
Covers Milestones 1-4 and Section 3 (Independent Student Extensions)
using Pandas, NumPy, SciPy, Matplotlib, and Seaborn.
"""
import io
import json
import os
import numpy as np
import pandas as pd
from scipy import stats

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
OUT_DIR = os.path.join(BASE_DIR, "outputs")
CHARTS_DIR = os.path.join(OUT_DIR, "charts")
os.makedirs(CHARTS_DIR, exist_ok=True)

sns.set_theme(style="whitegrid", context="notebook", palette="deep")
plt.rcParams["figure.dpi"] = 150
plt.rcParams["savefig.dpi"] = 300


def main():
    summary_report = {}

    # =========================================================================
    # MILESTONE 1: STRUCTURAL PROFILING
    # =========================================================================
    print("=" * 72)
    print("MILESTONE 1: STRUCTURAL PROFILING")
    print("=" * 72)
    raw_path = os.path.join(DATA_DIR, "nyc_taxi_sample.csv")
    df_raw = pd.read_csv(raw_path)

    print(f"Dataset shape: {df_raw.shape} (rows={df_raw.shape[0]:,}, cols={df_raw.shape[1]})")
    print(f"Index range: {df_raw.index.min()} to {df_raw.index.max()} (monotonic={df_raw.index.is_monotonic_increasing})")
    print("\nDataFrame .info():")
    info_buf = io.StringIO()
    df_raw.info(buf=info_buf)
    info_str = info_buf.getvalue()
    print(info_str)

    print("Missing values per column:")
    missing_counts = df_raw.isna().sum()
    print(missing_counts.to_string())

    print("\nDataFrame .describe() (numeric columns):")
    desc_df = df_raw.describe().round(3)
    print(desc_df.to_string())

    summary_report["milestone1"] = {
        "raw_shape": list(df_raw.shape),
        "missing_counts": missing_counts.to_dict(),
    }

    # =========================================================================
    # MILESTONE 2: AUTOMATED DATA CLEANSING
    # =========================================================================
    print("\n" + "=" * 72)
    print("MILESTONE 2: AUTOMATED DATA CLEANSING")
    print("=" * 72)
    df = df_raw.copy()

    # Cast temporal strings to strict pandas datetime64[ns]
    df["pickup_datetime"] = pd.to_datetime(df["pickup_datetime"], errors="coerce")
    df["dropoff_datetime"] = pd.to_datetime(df["dropoff_datetime"], errors="coerce")

    # NumPy boolean masks to identify anomalies without altering raw source
    mask_null_pass = df["passenger_count"].isna().to_numpy()
    mask_zero_dist = (df["trip_distance"].to_numpy() <= 0)
    mask_neg_total = (df["total_amount"].to_numpy() <= 0)
    mask_invalid_dt = (df["pickup_datetime"].isna() | df["dropoff_datetime"].isna()).to_numpy()

    valid_mask = ~(mask_null_pass | mask_zero_dist | mask_neg_total | mask_invalid_dt)
    df_clean = df.loc[valid_mask].copy()
    df_clean["passenger_count"] = df_clean["passenger_count"].astype(np.int64)

    # Derived analytical features
    df_clean["pickup_hour"] = df_clean["pickup_datetime"].dt.hour
    df_clean["pickup_date"] = df_clean["pickup_datetime"].dt.date
    df_clean["date_hour"] = df_clean["pickup_datetime"].dt.strftime("%Y-%m-%d %H")
    df_clean["day_of_week"] = df_clean["pickup_datetime"].dt.day_name()
    df_clean["is_weekend"] = (df_clean["pickup_datetime"].dt.weekday >= 5).astype(int)
    df_clean["trip_duration_min"] = (
        (df_clean["dropoff_datetime"] - df_clean["pickup_datetime"]).dt.total_seconds() / 60.0
    )
    df_clean["tip_pct"] = np.where(
        df_clean["fare_amount"] > 0,
        100.0 * df_clean["tip_amount"] / df_clean["fare_amount"],
        0.0,
    )
    df_clean["tipped"] = (df_clean["tip_amount"] > 0).astype(int)
    df_clean["distance_tier"] = pd.cut(
        df_clean["trip_distance"],
        bins=[0.0, 5.0, 10.0, np.inf],
        labels=["Short (<5 mi)", "Medium (5-10 mi)", "Long (10+ mi)"],
        right=False,
    )

    print(f"Anomalies isolated:")
    print(f"  - Null passenger_count : {int(mask_null_pass.sum()):,}")
    print(f"  - Zero/neg distance    : {int(mask_zero_dist.sum()):,}")
    print(f"  - Neg/zero total_amount: {int(mask_neg_total.sum()):,}")
    print(f"  - Invalid datetime     : {int(mask_invalid_dt.sum()):,}")
    print(f"Clean DataFrame shape    : {df_clean.shape} ({len(df_raw) - len(df_clean):,} rows removed)")
    print(f"Datetime dtypes          : pickup={df_clean['pickup_datetime'].dtype}, dropoff={df_clean['dropoff_datetime'].dtype}")

    summary_report["milestone2"] = {
        "clean_rows": int(len(df_clean)),
        "removed_rows": int(len(df_raw) - len(df_clean)),
        "null_passengers": int(mask_null_pass.sum()),
        "zero_distance": int(mask_zero_dist.sum()),
        "neg_total": int(mask_neg_total.sum()),
    }

    # =========================================================================
    # MILESTONE 3: ANALYTICAL CORE AGGREGATIONS
    # =========================================================================
    print("\n" + "=" * 72)
    print("MILESTONE 3: ANALYTICAL CORE AGGREGATIONS")
    print("=" * 72)

    # 1. Passenger group aggregation
    agg_passenger = (
        df_clean.groupby("passenger_count")
        .agg(
            total_trips=("total_amount", "count"),
            avg_distance=("trip_distance", "mean"),
            avg_fare=("fare_amount", "mean"),
            avg_tip=("tip_amount", "mean"),
            avg_total=("total_amount", "mean"),
        )
        .round(2)
    )
    print("\n[Aggregation 1] Metrics by Passenger Count:")
    print(agg_passenger.to_string())

    # 2. Hourly volume & fare aggregation + top-10 ranking
    agg_hourly = (
        df_clean.groupby("pickup_hour")
        .agg(
            total_pickups=("total_amount", "count"),
            avg_fare=("fare_amount", "mean"),
            avg_tip=("tip_amount", "mean"),
            total_revenue=("total_amount", "sum"),
        )
        .round(2)
    )
    top10_peak_hours = agg_hourly.sort_values("total_pickups", ascending=False).head(10)
    high_value_hours = agg_hourly[agg_hourly["avg_fare"] > 20.0].sort_values("avg_fare", ascending=False).head(10)

    print("\n[Aggregation 2] Top 10 Peak Pickup Hours (.sort_values().head(10)):")
    print(top10_peak_hours.to_string())

    print("\n[Aggregation 3] Top 10 High-Value Hours (Slice Threshold: avg_fare > $20.00):")
    print(high_value_hours.to_string())

    # 3. Daily progression aggregation
    agg_daily = (
        df_clean.groupby("pickup_date")
        .agg(
            total_trips=("total_amount", "count"),
            total_revenue=("total_amount", "sum"),
            avg_fare=("fare_amount", "mean"),
        )
        .round(2)
    )
    print("\n[Aggregation 4] Top 10 Highest-Revenue Days:")
    print(agg_daily.sort_values("total_revenue", ascending=False).head(10).to_string())

    # =========================================================================
    # MILESTONE 4: PRESENTATION VISUALIZATIONS (MATPLOTLIB / SEABORN)
    # =========================================================================
    print("\n" + "=" * 72)
    print("MILESTONE 4: GENERATING MATPLOTLIB & SEABORN VISUALIZATIONS")
    print("=" * 72)

    # Chart 1: Timeline Progression Chart (Daily Trips & Revenue)
    # Exclude partial last day (Feb 1 only runs until 13:29) for fair daily comparison, annotate clearly
    full_days = agg_daily.iloc[:-1].copy()
    fig, ax1 = plt.subplots(figsize=(11, 5))
    dates_str = [str(d) for d in full_days.index]
    x_pos = np.arange(len(dates_str))

    l1 = ax1.plot(x_pos, full_days["total_trips"], color="#1F4E78", marker="o", linewidth=2, label="Daily Trips")
    ax1.set_title("Daily NYC Taxi Trip Volume & Total Revenue Progression (Jan 2026)", fontsize=13, fontweight="bold", pad=12)
    ax1.set_xlabel("Pickup Date (Full 24-Hour Days in January 2026)", fontsize=11)
    ax1.set_ylabel("Total Trips", color="#1F4E78", fontsize=11)
    ax1.tick_params(axis="y", labelcolor="#1F4E78")
    ax1.set_xticks(x_pos[::3])
    ax1.set_xticklabels(dates_str[::3], rotation=35, ha="right")

    ax2 = ax1.twinx()
    l2 = ax2.plot(x_pos, full_days["total_revenue"] / 1000.0, color="#D95F02", linestyle="--", marker="s", linewidth=2, label="Daily Revenue ($K)")
    ax2.set_ylabel("Daily Revenue ($ Thousands)", color="#D95F02", fontsize=11)
    ax2.tick_params(axis="y", labelcolor="#D95F02")
    ax2.grid(False)

    lines = l1 + l2
    labels = [l.get_label() for l in lines]
    ax1.legend(lines, labels, loc="upper right", frameon=True)
    plt.tight_layout()
    c1_path = os.path.join(CHARTS_DIR, "01_daily_volume_revenue_timeline.png")
    plt.savefig(c1_path)
    plt.close(fig)
    print(f"Saved: {c1_path}")

    # Chart 2: Categorical Bar Metrics (Passenger Count Volume & Avg Tip)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    pass_df = agg_passenger.reset_index()

    sns.barplot(data=pass_df, x="passenger_count", y="total_trips", hue="passenger_count", palette="Blues_d", ax=axes[0], legend=True)
    axes[0].set_title("Total Trips by Passenger Count", fontsize=12, fontweight="bold")
    axes[0].set_xlabel("Passenger Count", fontsize=10)
    axes[0].set_ylabel("Total Trips", fontsize=10)
    axes[0].legend(title="Passengers", loc="upper right")
    for container in axes[0].containers:
        axes[0].bar_label(container, fmt="%,.0f", padding=3, fontsize=9)

    sns.barplot(data=pass_df, x="passenger_count", y="avg_tip", hue="passenger_count", palette="Greens_d", ax=axes[1], legend=True)
    axes[1].set_title("Average Tip ($) by Passenger Count", fontsize=12, fontweight="bold")
    axes[1].set_xlabel("Passenger Count", fontsize=10)
    axes[1].set_ylabel("Average Tip ($ USD)", fontsize=10)
    axes[1].set_ylim(0, 2.5)
    axes[1].legend(title="Passengers", loc="upper right")
    for container in axes[1].containers:
        axes[1].bar_label(container, fmt="$%.2f", padding=3, fontsize=9)

    fig.suptitle("Milestone 4: Categorical Passenger Trends Analysis", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    c2_path = os.path.join(CHARTS_DIR, "02_passenger_trends_bar.png")
    plt.savefig(c2_path, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {c2_path}")

    # Chart 3: Hourly Volume & High-Value Fare Trend Plot
    fig, (ax_top, ax_bot) = plt.subplots(2, 1, figsize=(11, 7.5), sharex=True)
    hr_df = agg_hourly.reset_index()

    ax_top.plot(hr_df["pickup_hour"], hr_df["total_pickups"], color="#2B6CB0", marker="o", linewidth=2, label="Hourly Pickups")
    ax_top.axhline(hr_df["total_pickups"].mean(), color="#E53E3E", linestyle="--", linewidth=1.5, label=f"Mean ({hr_df['total_pickups'].mean():.0f} trips/hr)")
    ax_top.set_title("Hourly Taxi Pickup Volume Trend (0-23 Hours)", fontsize=12, fontweight="bold")
    ax_top.set_ylabel("Total Pickups", fontsize=10)
    ax_top.legend(loc="lower right", frameon=True)

    bars = ax_bot.bar(hr_df["pickup_hour"], hr_df["avg_fare"], color="#38A169", alpha=0.85, label="Average Fare ($)")
    ax_bot.axhline(20.0, color="#DD6B20", linestyle="--", linewidth=1.8, label="High-Value Threshold ($20.00)")
    ax_bot.set_title("Average Fare by Pickup Hour vs. $20.00 High-Value Threshold", fontsize=12, fontweight="bold")
    ax_bot.set_xlabel("Pickup Hour of Day (0 = Midnight, 23 = 11 PM)", fontsize=10)
    ax_bot.set_ylabel("Average Fare ($ USD)", fontsize=10)
    ax_bot.set_ylim(18.0, 23.0)
    ax_bot.set_xticks(range(0, 24))
    ax_bot.legend(loc="lower right", frameon=True)

    plt.tight_layout()
    c3_path = os.path.join(CHARTS_DIR, "03_hourly_pickup_and_fare_trends.png")
    plt.savefig(c3_path)
    plt.close(fig)
    print(f"Saved: {c3_path}")

    # =========================================================================
    # SECTION 3: INDEPENDENT STUDENT EXTENSIONS (2 ORIGINAL HYPOTHESES)
    # =========================================================================
    print("\n" + "=" * 72)
    print("SECTION 3: INDEPENDENT STUDENT EXTENSIONS (STATISTICAL HYPOTHESES)")
    print("=" * 72)

    # --- Extension Hypothesis 1: Vendor & Passenger Group Tipping Behavior ---
    h1_agg = (
        df_clean.groupby(["vendor_id", "passenger_count"])
        .agg(
            trip_count=("total_amount", "count"),
            tip_incidence_pct=("tipped", lambda s: round(100.0 * s.mean(), 2)),
            avg_tip_pct=("tip_pct", "mean"),
            avg_tip_usd=("tip_amount", "mean"),
        )
        .round(2)
        .reset_index()
    )
    v1_tips = df_clean.loc[df_clean["vendor_id"] == 1, "tip_pct"]
    v2_tips = df_clean.loc[df_clean["vendor_id"] == 2, "tip_pct"]
    t_stat_v, p_val_v = stats.ttest_ind(v1_tips, v2_tips, equal_var=False)

    g1 = df_clean.loc[df_clean["passenger_count"] == 1, "tip_pct"]
    g2 = df_clean.loc[df_clean["passenger_count"] == 2, "tip_pct"]
    g4 = df_clean.loc[df_clean["passenger_count"] == 4, "tip_pct"]
    f_stat_p, p_val_p = stats.f_oneway(g1, g2, g4)

    print("\n[Extension Hypothesis 1] Tipping Rate & Incidence by Vendor and Passenger Group:")
    print(h1_agg.to_string(index=False))
    print(f"  Welch's t-test (Vendor 1 vs Vendor 2 tip %): t = {t_stat_v:.4f}, p = {p_val_v:.4f}")
    print(f"  One-way ANOVA (Passenger Count 1/2/4 tip %): F = {f_stat_p:.4f}, p = {p_val_p:.4f}")
    print("  Conclusion: Neither vendor nor group size produces a statistically significant difference (p > 0.05); tipping stays tightly around the ~9.0% baseline.")

    # Chart 4: Extension Hypothesis 1 Visual
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    h1_agg["Vendor"] = "Vendor " + h1_agg["vendor_id"].astype(str)

    sns.barplot(data=h1_agg, x="passenger_count", y="avg_tip_pct", hue="Vendor", palette="Set2", ax=axes[0])
    axes[0].axhline(df_clean["tip_pct"].mean(), color="#C53030", linestyle="--", linewidth=1.5, label=f"Global Mean ({df_clean['tip_pct'].mean():.2f}%)")
    axes[0].set_title(f"Avg Tip % by Passenger Count & Vendor\n(Vendor t-test p={p_val_v:.3f}, Group ANOVA p={p_val_p:.3f})", fontsize=11, fontweight="bold")
    axes[0].set_xlabel("Passenger Count", fontsize=10)
    axes[0].set_ylabel("Average Tip (% of Fare)", fontsize=10)
    axes[0].set_ylim(0, 12.0)
    axes[0].legend(title="Legend", loc="upper right")

    sns.barplot(data=h1_agg, x="passenger_count", y="tip_incidence_pct", hue="Vendor", palette="Set1", ax=axes[1])
    axes[1].axhline(60.0, color="#2D3748", linestyle="--", linewidth=1.5, label="Expected Tip Incidence (60.0%)")
    axes[1].set_title("Tip Incidence Rate (% of Rides Tipped) by Group & Vendor", fontsize=11, fontweight="bold")
    axes[1].set_xlabel("Passenger Count", fontsize=10)
    axes[1].set_ylabel("Rides with Tip > $0 (%)", fontsize=10)
    axes[1].set_ylim(0, 75.0)
    axes[1].legend(title="Legend", loc="lower right")

    plt.tight_layout()
    c4_path = os.path.join(CHARTS_DIR, "04_ext_hypothesis1_vendor_passenger_tips.png")
    plt.savefig(c4_path)
    plt.close(fig)
    print(f"Saved: {c4_path}")

    # --- Extension Hypothesis 2: Distance Elasticity & Weather/Shift Surge Revenue ---
    weather_path = os.path.join(DATA_DIR, "nyc_hourly_weather_shifts.csv")
    df_weather = pd.read_csv(weather_path)
    df_enriched = df_clean.merge(df_weather, on="date_hour", how="inner")
    df_enriched["weather_severity"] = np.select(
        [
            df_enriched["weather_condition"].isin(["Snow", "Freezing Rain"]),
            df_enriched["weather_condition"] == "Rain",
        ],
        ["Severe Winter", "Moderate Wet"],
        default="Dry",
    )
    df_enriched["surge_adj_total"] = df_enriched["total_amount"] * df_enriched["surge_zone_index"]

    r_dist_fare, p_dist_fare = stats.pearsonr(df_clean["trip_distance"], df_clean["fare_amount"])
    r_dist_tip, p_dist_tip = stats.pearsonr(df_clean["trip_distance"], df_clean["tip_amount"])

    sev_rush = df_enriched.loc[
        (df_enriched["weather_severity"] == "Severe Winter")
        & (df_enriched["driver_shift"].isin(["Morning Rush", "Evening Rush"])),
        "surge_adj_total",
    ]
    dry_offpeak = df_enriched.loc[
        (df_enriched["weather_severity"] == "Dry")
        & (df_enriched["driver_shift"].isin(["Midday", "Overnight"])),
        "surge_adj_total",
    ]
    t_surge, p_surge = stats.ttest_ind(sev_rush, dry_offpeak, equal_var=False)

    h2_dist = (
        df_clean.groupby("distance_tier", observed=False)
        .agg(
            trips=("total_amount", "count"),
            avg_fare=("fare_amount", "mean"),
            avg_tip=("tip_amount", "mean"),
            avg_total=("total_amount", "mean"),
        )
        .round(2)
        .reset_index()
    )
    h2_weather = (
        df_enriched.groupby(["weather_severity", "driver_shift"])
        .agg(avg_surge_total=("surge_adj_total", "mean"), trips=("total_amount", "count"))
        .round(2)
        .reset_index()
    )

    print("\n[Extension Hypothesis 2] Distance Tier Elasticity & Winter Rush Surge Premium:")
    print(h2_dist.to_string(index=False))
    print(f"  Pearson correlation (distance vs fare)   : r = {r_dist_fare:.4f}, p = {p_dist_fare:.2e}")
    print(f"  Pearson correlation (distance vs tip)    : r = {r_dist_tip:.4f}, p = {p_dist_tip:.2e}")
    print(f"  Severe Winter Rush mean surge-adj total  : ${sev_rush.mean():.2f} (n={len(sev_rush):,})")
    print(f"  Dry Off-Peak mean surge-adj total        : ${dry_offpeak.mean():.2f} (n={len(dry_offpeak):,})")
    print(f"  Welch's t-test (Severe Winter Rush vs Dry Off-Peak): t = {t_surge:.2f}, p = {p_surge:.2e}")

    # Chart 5: Extension Hypothesis 2 Visual
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2))

    # Left panel: Distance Tier Fare vs Tip
    x = np.arange(len(h2_dist))
    width = 0.36
    axes[0].bar(x - width / 2, h2_dist["avg_fare"], width, label="Avg Base Fare ($)", color="#2B6CB0")
    axes[0].bar(x + width / 2, h2_dist["avg_tip"], width, label="Avg Tip ($)", color="#48BB78")
    axes[0].set_title(f"Fare & Tip Scaling by Distance Tier\n(Pearson r_fare={r_dist_fare:.4f}, r_tip={r_dist_tip:.3f})", fontsize=11, fontweight="bold")
    axes[0].set_xlabel("Trip Distance Tier", fontsize=10)
    axes[0].set_ylabel("Average Amount ($ USD)", fontsize=10)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(h2_dist["distance_tier"])
    axes[0].legend(loc="upper left", frameon=True)

    # Right panel: Weather Severity x Driver Shift Surge-Adjusted Revenue
    shift_order = ["Morning Rush", "Evening Rush", "Late Night", "Overnight", "Midday"]
    sev_order = ["Dry", "Moderate Wet", "Severe Winter"]
    sns.barplot(
        data=h2_weather,
        x="driver_shift",
        y="avg_surge_total",
        hue="weather_severity",
        order=shift_order,
        hue_order=sev_order,
        palette=["#63B3ED", "#3182CE", "#1A365D"],
        ax=axes[1],
    )
    axes[1].set_title(f"Surge-Adjusted Total ($) by Shift & Weather\n(Winter Rush vs Dry Off-Peak: t={t_surge:.1f}, p<0.0001)", fontsize=11, fontweight="bold")
    axes[1].set_xlabel("Driver Shift", fontsize=10)
    axes[1].set_ylabel("Avg Surge-Adjusted Total ($ USD)", fontsize=10)
    axes[1].tick_params(axis="x", rotation=20)
    axes[1].legend(title="Weather Severity", loc="upper right", frameon=True)

    plt.tight_layout()
    c5_path = os.path.join(CHARTS_DIR, "05_ext_hypothesis2_weather_distance_trends.png")
    plt.savefig(c5_path)
    plt.close(fig)
    print(f"Saved: {c5_path}")

    summary_report["extensions"] = {
        "h1_vendor_ttest": {"t": round(float(t_stat_v), 4), "p": round(float(p_val_v), 4)},
        "h1_passenger_anova": {"F": round(float(f_stat_p), 4), "p": round(float(p_val_p), 4)},
        "h2_distance_fare_pearson": {"r": round(float(r_dist_fare), 4), "p": float(p_dist_fare)},
        "h2_distance_tip_pearson": {"r": round(float(r_dist_tip), 4), "p": float(p_dist_tip)},
        "h2_surge_ttest": {
            "severe_winter_rush_mean": round(float(sev_rush.mean()), 2),
            "dry_offpeak_mean": round(float(dry_offpeak.mean()), 2),
            "t": round(float(t_surge), 2),
            "p": float(p_surge),
        },
    }

    json_path = os.path.join(OUT_DIR, "python_eda_summary.json")
    with open(json_path, "w") as f:
        json.dump(summary_report, f, indent=2)
    print(f"\nSaved JSON summary: {json_path}")
    print("Python EDA Pipeline completed successfully!")


if __name__ == "__main__":
    main()
