-- ============================================================
-- CSC 103 Final Project - Step 4: Guided Analytical Queries
-- ============================================================

-- Query 1 (Passenger Trends): Do larger groups provide unique tipping distributions?
SELECT
    passenger_count,
    COUNT(*) AS total_trips,
    ROUND(AVG(tip_amount), 2) AS avg_tip
FROM ny_taxi_clean
GROUP BY passenger_count
ORDER BY passenger_count;

-- Query 2 (Peak Hours): Identify the high-velocity volume pickup hours
SELECT
    HOUR(pickup_time) AS pickup_hour,
    COUNT(*) AS total_pickups
FROM ny_taxi_clean
GROUP BY HOUR(pickup_time)
ORDER BY total_pickups DESC;

-- Query 3 (High-Value Routes): Track targeted shifts yielding elevated average fares
SELECT
    HOUR(pickup_time) AS pickup_hour,
    ROUND(AVG(fare_amount), 2) AS avg_fare
FROM ny_taxi_clean
GROUP BY HOUR(pickup_time)
HAVING AVG(fare_amount) > 20.0
ORDER BY avg_fare DESC;
