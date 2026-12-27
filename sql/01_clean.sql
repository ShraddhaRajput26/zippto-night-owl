-- Cleaning pipeline (DuckDB). Raw tables: raw_orders, stores, experiment, customers, cost_rider.

-- Step 1: UTC -> IST (legacy_pos stamps end in 'Z'; app rows are already IST) and normalise city names.
CREATE OR REPLACE TABLE stg AS
SELECT order_id, customer_id, store_id, rider_id, source_system, status,
  CASE lower(trim(city))
    WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
    WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
    WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END AS city,
  city AS city_raw,
  CAST(replace(rtrim(created_at,'Z'),'T',' ') AS TIMESTAMP)
    + CASE WHEN created_at LIKE '%Z' THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END AS ts_ist,
  created_at LIKE '%Z' AS was_utc,
  CAST(gmv AS DOUBLE) gmv, CAST(discount AS DOUBLE) discount, CAST(delivery_fee AS DOUBLE) delivery_fee,
  promo_code, CAST(promised_minutes AS INT) promised_minutes,
  TRY_CAST(delivered_minutes AS DOUBLE) delivered_minutes,
  lower(is_test)='true' AS is_test
FROM raw_orders;

-- Step 2: one row per order_id (copies differ only in city spelling and/or source clock).
CREATE OR REPLACE TABLE dedup AS
SELECT * EXCLUDE rn FROM (
  SELECT *, row_number() OVER (PARTITION BY order_id ORDER BY was_utc) rn FROM stg) WHERE rn=1;

-- Step 3: drop test orders.
CREATE OR REPLACE TABLE no_test AS SELECT * FROM dedup WHERE NOT is_test;

-- Step 4: refunds are negative rows 'X-R' stamped 6h after order X; attach them to X
-- so they inherit X's night/day label and launch period.
CREATE OR REPLACE TABLE refunds AS
SELECT regexp_replace(order_id,'-R$','') AS order_id, -sum(gmv) AS refund
FROM no_test WHERE status='REFUNDED' GROUP BY 1;

-- Step 5: delivered orders with economics. Store cost is added in step 6.
CREATE OR REPLACE TABLE base AS
SELECT o.order_id, o.customer_id, o.store_id, o.city, o.ts_ist, hour(o.ts_ist) AS hour,
  CAST(o.ts_ist AS DATE) AS order_date,
  CAST(date_trunc('week', o.ts_ist) AS DATE) AS week,
  hour(o.ts_ist) < 4 AS is_night,
  o.ts_ist >= TIMESTAMP '2026-09-28' AS since_launch,
  o.gmv, o.discount, o.delivery_fee, o.promo_code, o.promised_minutes, o.delivered_minutes,
  o.delivered_minutes <= o.promised_minutes AS on_time,
  coalesce(r.refund,0) AS refund,
  0.22*(o.gmv-o.discount) + o.delivery_fee AS net_revenue,
  c.rider_cost_per_order AS rider_cost,
  7.0 AS packaging_cost,
  e.experiment_group
FROM no_test o
LEFT JOIN refunds r USING (order_id)
LEFT JOIN cost_rider c ON c.hour = hour(o.ts_ist)
LEFT JOIN experiment e USING (customer_id)
WHERE o.status='DELIVERED';

-- Step 6: night store cost = INR 2,300 x every night-enabled store x every night since launch
-- (idle store-nights included), spread over the city's night orders.
CREATE OR REPLACE TABLE store_nights AS
SELECT s.store_id, s.city, CAST(d AS DATE) AS night_date, 2300.0 AS cost
FROM stores s, range(DATE '2026-09-28', (SELECT max(order_date) FROM base) + 1, INTERVAL 1 DAY) t(d)
WHERE lower(s.night_enabled)='true';

CREATE OR REPLACE TABLE store_cost_per_order AS
SELECT sn.city, sum(sn.cost) / (SELECT count(*) FROM base b WHERE b.city=sn.city AND b.is_night AND b.since_launch) AS per_order
FROM store_nights sn GROUP BY sn.city;

CREATE OR REPLACE TABLE orders_clean AS
SELECT b.*,
  CASE WHEN is_night AND since_launch THEN p.per_order ELSE 0 END AS store_cost,
  net_revenue - rider_cost - packaging_cost
    - CASE WHEN is_night AND since_launch THEN p.per_order ELSE 0 END AS contribution
FROM base b LEFT JOIN store_cost_per_order p USING (city);
