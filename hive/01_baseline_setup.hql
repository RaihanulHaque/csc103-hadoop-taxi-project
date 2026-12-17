-- ============================================================
-- CSC 103 Final Project - Steps 2 & 3: Raw & Clean Tables
-- ============================================================

DROP TABLE IF EXISTS ny_taxi_raw;
CREATE EXTERNAL TABLE IF NOT EXISTS ny_taxi_raw (
    vendor_id        INT,
    pickup_datetime  STRING,
    dropoff_datetime STRING,
    passenger_count  INT,
    trip_distance    DOUBLE,
    fare_amount      DOUBLE,
    tip_amount       DOUBLE,
    total_amount     DOUBLE
)
ROW FORMAT DELIMITED
FIELDS TERMINATED BY ','
STORED AS TEXTFILE
LOCATION '/user/student/taxi_project/raw_data/'
TBLPROPERTIES ("skip.header.line.count"="1");

DROP TABLE IF EXISTS ny_taxi_clean;
CREATE TABLE ny_taxi_clean AS
SELECT
    vendor_id,
    CAST(pickup_datetime AS TIMESTAMP) AS pickup_time,
    passenger_count,
    trip_distance,
    fare_amount,
    tip_amount,
    total_amount
FROM ny_taxi_raw
WHERE total_amount > 0
  AND trip_distance > 0
  AND passenger_count IS NOT NULL;

-- Audit row counts before and after cleaning
SELECT
    'ny_taxi_raw' AS table_name,
    COUNT(*) AS row_count
FROM ny_taxi_raw
UNION ALL
SELECT
    'ny_taxi_clean' AS table_name,
    COUNT(*) AS row_count
FROM ny_taxi_clean;
