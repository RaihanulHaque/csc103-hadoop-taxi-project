-- ============================================================
-- CSC 103 Final Project - Section 3, Task A:
-- Supplementary Dataset Integration & Multi-Table JOIN
-- ============================================================

DROP TABLE IF EXISTS nyc_weather_shifts;
CREATE EXTERNAL TABLE IF NOT EXISTS nyc_weather_shifts (
    date_hour         STRING,
    weather_date      STRING,
    hour_of_day       INT,
    day_of_week       STRING,
    is_weekend        INT,
    driver_shift      STRING,
    weather_condition STRING,
    temp_fahrenheit   DOUBLE,
    precipitation_in  DOUBLE,
    surge_zone_index  DOUBLE
)
ROW FORMAT DELIMITED
FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION '/user/student/taxi_project/weather_data/'
TBLPROPERTIES ("skip.header.line.count"="1");

-- Verify secondary dataset record count (must be >= 500)
SELECT COUNT(*) AS weather_shift_records FROM nyc_weather_shifts;

-- Explicit multi-table INNER JOIN integrating primary taxi data with hourly weather & shifts
DROP TABLE IF EXISTS ny_taxi_enriched;
CREATE TABLE ny_taxi_enriched AS
SELECT
    t.vendor_id,
    t.pickup_time,
    t.passenger_count,
    t.trip_distance,
    t.fare_amount,
    t.tip_amount,
    t.total_amount,
    w.date_hour,
    w.day_of_week,
    w.is_weekend,
    w.driver_shift,
    w.weather_condition,
    w.temp_fahrenheit,
    w.precipitation_in,
    w.surge_zone_index
FROM ny_taxi_clean t
INNER JOIN nyc_weather_shifts w
    ON DATE_FORMAT(t.pickup_time, 'yyyy-MM-dd HH') = w.date_hour;

-- Summary verification of joined dataset by weather condition
SELECT
    weather_condition,
    COUNT(*) AS matched_trips,
    ROUND(AVG(temp_fahrenheit), 1) AS avg_temp_f,
    ROUND(AVG(surge_zone_index), 2) AS avg_surge_idx,
    ROUND(AVG(total_amount), 2) AS avg_base_total
FROM ny_taxi_enriched
GROUP BY weather_condition
ORDER BY matched_trips DESC;
