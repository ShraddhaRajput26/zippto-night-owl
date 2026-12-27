-- Q1
SELECT count(*) AS delivered_orders FROM orders_clean;
-- Q2
SELECT rank() OVER (ORDER BY sum(gmv-refund) DESC) AS rank, city, round(sum(gmv-refund),2) AS net_gmv_inr
FROM orders_clean WHERE since_launch GROUP BY city ORDER BY rank;
-- Q3
SELECT round(100.0*avg(is_night::INT),2) AS night_share_pct FROM orders_clean WHERE since_launch;
-- Q4
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, round(avg(gmv),2) AS aov_inr
FROM orders_clean WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q5
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, round(100.0*avg(on_time::INT),2) AS on_time_pct
FROM orders_clean WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q6
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, round(avg(contribution),2) AS cm_per_order_inr
FROM orders_clean WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q7
SELECT city, round(avg(contribution),2) AS night_cm_per_order_inr
FROM orders_clean WHERE since_launch AND is_night GROUP BY city ORDER BY 2;
-- Q8
SELECT round(100.0*count(*) FILTER (WHERE n>=2)/count(*),2) AS night_repeat_pct
FROM (SELECT customer_id, count(*) n FROM orders_clean WHERE since_launch AND is_night GROUP BY 1);
-- Q9
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, round(100.0*sum(refund)/sum(gmv),3) AS refund_rate_pct
FROM orders_clean WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q10
SELECT (SELECT count(*) FROM stg) - (SELECT count(*) FROM dedup) AS duplicate_rows_removed;
-- Q11
SELECT count(*) AS raw_utc_rows FROM stg WHERE was_utc;
-- Q12
WITH n AS (SELECT customer_id, count(*) orders FROM orders_clean WHERE since_launch AND is_night GROUP BY 1),
g AS (SELECT e.experiment_group, sum(coalesce(n.orders,0))*1.0/count(*) AS per_user
      FROM experiment e LEFT JOIN n USING (customer_id) GROUP BY 1)
SELECT round(f.per_user,4) AS free_delivery, round(c.per_user,4) AS control,
  round(100*(f.per_user/c.per_user-1),2) AS lift_pct
FROM g f, g c WHERE f.experiment_group='free_delivery' AND c.experiment_group='control';
