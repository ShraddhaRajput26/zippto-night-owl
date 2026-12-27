# Answer table

## Q1

**Answer:** delivered_orders = 316981

```sql
SELECT count(*) AS delivered_orders FROM orders_clean;
```

## Q2

**Answer:** rank = 1, city = Bengaluru, net_gmv_inr = 32123771.74; rank = 2, city = Mumbai, net_gmv_inr = 29164027.49; rank = 3, city = Gurugram, net_gmv_inr = 17017372.66; rank = 4, city = Hyderabad, net_gmv_inr = 16815852.52

```sql
SELECT rank() OVER (ORDER BY sum(gmv-refund) DESC) AS rank, city, round(sum(gmv-refund),2) AS net_gmv_inr
FROM orders_clean WHERE since_launch GROUP BY city ORDER BY rank;
```

## Q3

**Answer:** night_share_pct = 16.89

```sql
SELECT round(100.0*avg(is_night::INT),2) AS night_share_pct FROM orders_clean WHERE since_launch;
```

## Q4

**Answer:** period = night, aov_inr = 475.08; period = day, aov_inr = 575.3

```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, round(avg(gmv),2) AS aov_inr
FROM orders_clean WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q5

**Answer:** period = night, on_time_pct = 80.31; period = day, on_time_pct = 66.58

```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, round(100.0*avg(on_time::INT),2) AS on_time_pct
FROM orders_clean WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q6

**Answer:** period = night, cm_per_order_inr = -21.52; period = day, cm_per_order_inr = 97.17

```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, round(avg(contribution),2) AS cm_per_order_inr
FROM orders_clean WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q7

**Answer:** city = Hyderabad, night_cm_per_order_inr = -52.14; city = Gurugram, night_cm_per_order_inr = -50.65; city = Mumbai, night_cm_per_order_inr = -9.41; city = Bengaluru, night_cm_per_order_inr = -1.77

```sql
SELECT city, round(avg(contribution),2) AS night_cm_per_order_inr
FROM orders_clean WHERE since_launch AND is_night GROUP BY city ORDER BY 2;
```

## Q8

**Answer:** night_repeat_pct = 85.72

```sql
SELECT round(100.0*count(*) FILTER (WHERE n>=2)/count(*),2) AS night_repeat_pct
FROM (SELECT customer_id, count(*) n FROM orders_clean WHERE since_launch AND is_night GROUP BY 1);
```

## Q9

**Answer:** period = night, refund_rate_pct = 2.719; period = day, refund_rate_pct = 1.81

```sql
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, round(100.0*sum(refund)/sum(gmv),3) AS refund_rate_pct
FROM orders_clean WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
```

## Q10

**Answer:** duplicate_rows_removed = 3702

```sql
SELECT (SELECT count(*) FROM stg) - (SELECT count(*) FROM dedup) AS duplicate_rows_removed;
```

## Q11

**Answer:** raw_utc_rows = 102224

```sql
SELECT count(*) AS raw_utc_rows FROM stg WHERE was_utc;
```

## Q12

**Answer:** free_delivery = 0.7467, control = 0.6501, lift_pct = 14.85

```sql
WITH n AS (SELECT customer_id, count(*) orders FROM orders_clean WHERE since_launch AND is_night GROUP BY 1),
g AS (SELECT e.experiment_group, sum(coalesce(n.orders,0))*1.0/count(*) AS per_user
      FROM experiment e LEFT JOIN n USING (customer_id) GROUP BY 1)
SELECT round(f.per_user,4) AS free_delivery, round(c.per_user,4) AS control,
  round(100*(f.per_user/c.per_user-1),2) AS lift_pct
FROM g f, g c WHERE f.experiment_group='free_delivery' AND c.experiment_group='control';
```
