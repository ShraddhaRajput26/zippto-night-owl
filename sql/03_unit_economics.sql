-- name: by_period
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS period, count(*) orders,
  avg(gmv) gmv, avg(discount) discount, avg(gmv-discount) net_of_discount, avg(net_revenue-delivery_fee) goods_margin,
  avg(delivery_fee) delivery_fee, avg(net_revenue) net_revenue, avg(rider_cost) rider, avg(packaging_cost) packaging,
  avg(store_cost) store, avg(contribution) contribution, avg(contribution-refund) contribution_after_refunds
FROM orders_clean WHERE since_launch GROUP BY 1 ORDER BY 1 DESC;
-- name: by_hourband_city
SELECT city, CASE WHEN hour<4 THEN '00-04 night' WHEN hour<10 THEN '04-10' WHEN hour<16 THEN '10-16' WHEN hour<22 THEN '16-22' ELSE '22-24' END AS hour_band,
  count(*) orders, avg(gmv) gmv, avg(net_revenue) net_revenue, avg(rider_cost) rider, avg(packaging_cost) packaging,
  avg(store_cost) store, avg(contribution) contribution, sum(contribution) total_contribution
FROM orders_clean WHERE since_launch GROUP BY 1,2 ORDER BY 1,2;
-- name: night_by_group
SELECT experiment_group, count(*) orders, avg(delivery_fee) delivery_fee, avg(net_revenue) net_revenue,
  avg(contribution) contribution, avg(net_revenue-rider_cost-packaging_cost) before_store_cost
FROM orders_clean WHERE since_launch AND is_night GROUP BY 1 ORDER BY 1;
-- name: night_by_week
SELECT week, count(*) orders, count(*)/(16.0*7) orders_per_store_night, avg(contribution+store_cost) before_store,
  avg(contribution+store_cost) - 2300.0*16*7/count(*) contribution
FROM orders_clean WHERE since_launch AND is_night GROUP BY 1 ORDER BY 1;
