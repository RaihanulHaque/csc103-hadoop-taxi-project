-- ============================================================
-- CSC 103 Final Project - Section 3, Task B:
-- Two Original Business Hypotheses & Compound Analytical Queries
-- ============================================================

-- ------------------------------------------------------------
-- HYPOTHESIS 1:
-- Adverse winter weather (Snow / Freezing Rain) during peak commuter
-- shifts (Morning Rush / Evening Rush) drives significantly higher
-- surge-adjusted revenue per trip and concentrates high-value rides
-- compared to dry off-peak shifts.
-- Techniques: Multi-table JOIN, CTE, Nested CASE, Window Functions
-- (RANK, SUM OVER PARTITION BY), and HAVING filter.
-- ------------------------------------------------------------
WITH shift_weather_stats AS (
    SELECT
        CASE
            WHEN w.weather_condition IN ('Snow', 'Freezing Rain') THEN 'Severe Winter'
            WHEN w.weather_condition = 'Rain' THEN 'Moderate Wet'
            ELSE 'Dry'
        END AS weather_severity,
        w.driver_shift,
        COUNT(*) AS total_trips,
        SUM(
            CASE
                WHEN t.fare_amount >= 25.0 THEN 1
                ELSE 0
            END
        ) AS high_value_trips,
        ROUND(AVG(t.fare_amount), 2) AS avg_base_fare,
        ROUND(AVG(t.total_amount * w.surge_zone_index), 2) AS avg_surge_adj_total,
        ROUND(SUM(t.total_amount * w.surge_zone_index), 2) AS total_surge_adj_revenue
    FROM ny_taxi_clean t
    INNER JOIN nyc_weather_shifts w
        ON DATE_FORMAT(t.pickup_time, 'yyyy-MM-dd HH') = w.date_hour
    GROUP BY
        CASE
            WHEN w.weather_condition IN ('Snow', 'Freezing Rain') THEN 'Severe Winter'
            WHEN w.weather_condition = 'Rain' THEN 'Moderate Wet'
            ELSE 'Dry'
        END,
        w.driver_shift
    HAVING COUNT(*) >= 500
)
SELECT
    weather_severity,
    driver_shift,
    total_trips,
    ROUND(100.0 * high_value_trips / total_trips, 2) AS high_value_trip_pct,
    avg_base_fare,
    avg_surge_adj_total,
    ROUND(
        100.0 * total_trips / SUM(total_trips) OVER (PARTITION BY weather_severity),
        2
    ) AS pct_of_severity_trips,
    RANK() OVER (
        PARTITION BY weather_severity
        ORDER BY avg_surge_adj_total DESC
    ) AS revenue_rank_in_weather
FROM shift_weather_stats
ORDER BY weather_severity, revenue_rank_in_weather;


-- ------------------------------------------------------------
-- HYPOTHESIS 2:
-- Weekend riders and multi-passenger groups traveling longer distances
-- (>= 5 miles) produce distinct tipping rates and revenue lifts relative
-- to the dataset-wide baseline compared to solo weekday commuters.
-- Techniques: Multi-table JOIN, Subquery for global baseline benchmark,
-- Nested CASE statements, Window Functions (DENSE_RANK, AVG OVER PARTITION),
-- and HAVING filter.
-- ------------------------------------------------------------
WITH segment_metrics AS (
    SELECT
        CASE WHEN w.is_weekend = 1 THEN 'Weekend' ELSE 'Weekday' END AS day_type,
        CASE
            WHEN t.passenger_count = 1 THEN 'Solo (1)'
            WHEN t.passenger_count = 2 THEN 'Pair (2)'
            ELSE 'Group (4)'
        END AS passenger_segment,
        CASE
            WHEN t.trip_distance < 5.0 THEN 'Short (<5 mi)'
            WHEN t.trip_distance < 10.0 THEN 'Medium (5-10 mi)'
            ELSE 'Long (10+ mi)'
        END AS distance_tier,
        COUNT(*) AS trip_count,
        ROUND(AVG(t.tip_amount), 2) AS avg_tip_usd,
        ROUND(AVG(100.0 * t.tip_amount / t.fare_amount), 2) AS avg_tip_pct,
        ROUND(AVG(t.total_amount), 2) AS avg_total_usd
    FROM ny_taxi_clean t
    INNER JOIN nyc_weather_shifts w
        ON DATE_FORMAT(t.pickup_time, 'yyyy-MM-dd HH') = w.date_hour
    GROUP BY
        CASE WHEN w.is_weekend = 1 THEN 'Weekend' ELSE 'Weekday' END,
        CASE
            WHEN t.passenger_count = 1 THEN 'Solo (1)'
            WHEN t.passenger_count = 2 THEN 'Pair (2)'
            ELSE 'Group (4)'
        END,
        CASE
            WHEN t.trip_distance < 5.0 THEN 'Short (<5 mi)'
            WHEN t.trip_distance < 10.0 THEN 'Medium (5-10 mi)'
            ELSE 'Long (10+ mi)'
        END
    HAVING COUNT(*) >= 200
),
global_benchmark AS (
    SELECT ROUND(AVG(100.0 * tip_amount / fare_amount), 2) AS baseline_tip_pct
    FROM ny_taxi_clean
)
SELECT
    s.day_type,
    s.passenger_segment,
    s.distance_tier,
    s.trip_count,
    s.avg_tip_usd,
    s.avg_tip_pct,
    ROUND(s.avg_tip_pct - g.baseline_tip_pct, 2) AS tip_pct_vs_baseline,
    s.avg_total_usd,
    ROUND(
        s.avg_total_usd - AVG(s.avg_total_usd) OVER (PARTITION BY s.day_type),
        2
    ) AS total_vs_daytype_avg,
    DENSE_RANK() OVER (
        PARTITION BY s.day_type
        ORDER BY s.avg_total_usd DESC
    ) AS value_rank_in_daytype
FROM segment_metrics s
CROSS JOIN global_benchmark g
ORDER BY s.day_type, value_rank_in_daytype;
