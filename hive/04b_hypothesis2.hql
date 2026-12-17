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
