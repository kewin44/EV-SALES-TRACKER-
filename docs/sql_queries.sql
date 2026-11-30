-- ============================================================================
-- VoltTrack EV Sales Tracker — 12 Required DBMS SQL Queries (SQLite)
-- Run these queries directly on db.sqlite3 in DB Browser for SQLite
-- ============================================================================

-- 1. SELECT: Retrieve all records from a table
SELECT id, name, country, founded_year
FROM tracker_manufacturer;

-- 2. WHERE: Filter records using a condition
SELECT id, name, segment, units_sold, base_price_lakhs, quarter
FROM tracker_evmodel
WHERE units_sold >= 1500 AND quarter = 'Q3 2025';

-- 3. ORDER BY / DISTINCT: Sort records and retrieve unique values
SELECT DISTINCT segment
FROM tracker_evmodel
ORDER BY segment ASC;

SELECT id, name, units_sold, battery_kwh
FROM tracker_evmodel
ORDER BY units_sold DESC;

-- 4. Aggregate functions: COUNT, SUM, AVG, MIN, MAX
SELECT
    COUNT(*) AS total_models,
    SUM(units_sold) AS total_units_sold,
    ROUND(AVG(units_sold), 2) AS avg_units_per_model,
    MIN(units_sold) AS min_units_sold,
    MAX(units_sold) AS max_units_sold
FROM tracker_evmodel;

-- 5. GROUP BY: Summarize records by category (segment)
SELECT
    segment,
    COUNT(*) AS model_count,
    SUM(units_sold) AS total_segment_units,
    ROUND(AVG(base_price_lakhs), 2) AS avg_price_lakhs
FROM tracker_evmodel
GROUP BY segment
ORDER BY total_segment_units DESC;

-- 6. HAVING: Filter grouped results (manufacturers with > 3000 total units sold)
SELECT
    m.name AS manufacturer,
    COUNT(e.id) AS model_count,
    SUM(e.units_sold) AS total_units
FROM tracker_manufacturer m
INNER JOIN tracker_evmodel e ON m.id = e.manufacturer_id
GROUP BY m.id, m.name
HAVING SUM(e.units_sold) > 3000
ORDER BY total_units DESC;

-- 7. INNER JOIN: Retrieve related records from two tables
SELECT
    m.name AS manufacturer,
    m.country,
    e.name AS model_name,
    e.segment,
    e.units_sold
FROM tracker_evmodel e
INNER JOIN tracker_manufacturer m ON e.manufacturer_id = m.id
ORDER BY e.units_sold DESC;

-- 8. JOIN 3 tables: Combine Manufacturer, EVModel, QuarterlySalesRecord, and SalesRegion
SELECT
    m.name AS manufacturer,
    e.name AS ev_model,
    r.name AS sales_region,
    r.hub_city,
    q.quarter,
    q.units_sold AS regional_units,
    q.revenue_crores
FROM tracker_quarterlysalesrecord q
INNER JOIN tracker_evmodel e ON q.ev_model_id = e.id
INNER JOIN tracker_manufacturer m ON e.manufacturer_id = m.id
INNER JOIN tracker_salesregion r ON q.sales_region_id = r.id
ORDER BY q.revenue_crores DESC;

-- 9. LEFT JOIN: Identify EV models that have no user reviews yet
SELECT
    e.id,
    e.name AS ev_model,
    e.units_sold,
    r.id AS review_id
FROM tracker_evmodel e
LEFT JOIN tracker_vehiclereview r ON e.id = r.ev_model_id
WHERE r.id IS NULL;

-- 10. Subquery: Find EV models selling above the average units_sold
SELECT
    name,
    segment,
    units_sold
FROM tracker_evmodel
WHERE units_sold > (
    SELECT AVG(units_sold)
    FROM tracker_evmodel
)
ORDER BY units_sold DESC;

-- 11. INSERT: Insert a test SalesRegion record and verify it
INSERT INTO tracker_salesregion (name, hub_city, charging_stations)
VALUES ('Central_Test', 'Bhopal', 320);

SELECT * FROM tracker_salesregion WHERE name = 'Central_Test';

-- 12. UPDATE / DELETE: Modify the test record, verify, delete it, and verify cleanup
UPDATE tracker_salesregion
SET charging_stations = 410
WHERE name = 'Central_Test';

SELECT * FROM tracker_salesregion WHERE name = 'Central_Test';

DELETE FROM tracker_salesregion
WHERE name = 'Central_Test';

SELECT * FROM tracker_salesregion WHERE name = 'Central_Test';
