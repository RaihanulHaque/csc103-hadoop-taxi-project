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
