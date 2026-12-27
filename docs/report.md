# Zippto Night Owl: do late-night orders make or lose money?

**Verdict: nights lose money today.** Contribution was **-₹21.52 per night order** against **+₹97.17 per day order** since launch, about ₹6.3 lakh lost in 8 weeks. Night orders cover rider and packaging cost (+₹48.71) but not the night store cost (₹70.23 per order).

Scope: 16 weeks from 3 Aug 2026, 4 cities. Night = 00:00-04:00 IST. Since launch = from 28 Sep 2026.

## 1. Data quality

| Issue | Rows affected | Fix |
|---|---|---|
| `legacy_pos` stamps in UTC, `app` in IST | 102,224 raw rows | Add 5h30m. 17,710 of them would otherwise have the wrong night/day label |
| 13 city spellings for 4 cities | 102,359 raw rows | Mapped to Bengaluru, Mumbai, Gurugram, Hyderabad |
| Duplicate `order_id` (copies differ only in city spelling or clock, if at all) | 3,702 removed | Keep one row per `order_id`, preferring the IST copy |
| Test orders (`C_TEST_QA`, ₹1 GMV) | 917 raw, 900 after dedup | Removed |
| Refunds as negative rows (`X-R`, stamped 6h after order `X`) | 10,005 | Joined to the original order, so they keep its night/day label and date |
| Cancelled orders | 8,661 | Excluded |
| Blank `delivered_minutes` | 18,921 raw | All on refund or cancelled rows; no delivered order affected |

| Stage | Rows |
|---|---|
| Raw | 340,249 |
| After de-duplication | 336,547 |
| After removing test orders | 335,647 |
| Less refund rows | -10,005 |
| Less cancelled rows | -8,661 |
| **Clean delivered orders** | **316,981** |

Check on the time-zone fix: after conversion there are **zero night orders before launch**, as there should be.

## 2. Unit economics (since launch, per order)

Net revenue = 22% × (GMV − discount) + delivery fee. Night store cost = ₹2,300 × 16 night stores × 56 nights = ₹20.6 lakh, spread over each city's night orders. All 896 store-nights had at least one order.

| ₹ per order | Night | Day |
|---|---|---|
| GMV | 475.08 | 575.30 |
| Discount | -10.84 | -11.73 |
| Goods margin (22%) | 102.13 | 123.99 |
| Delivery fee | 11.58 | 15.00 |
| **Net revenue** | **113.71** | **138.99** |
| Rider | -58.00 | -34.81 |
| Packaging | -7.00 | -7.00 |
| Night store | -70.23 | 0.00 |
| **Contribution** | **-21.52** | **97.17** |
| Contribution after refunds (sensitivity) | -34.44 | 86.76 |

![](hourband.png)

| City | 00-04 | 04-10 | 10-16 | 16-22 | 22-24 |
|---|---|---|---|---|---|
| Bengaluru | -1.77 | 98.01 | 98.86 | 97.25 | 88.85 |
| Mumbai | -9.41 | 97.36 | 98.29 | 97.77 | 90.41 |
| Gurugram | -50.65 | 97.75 | 98.79 | 98.38 | 90.26 |
| Hyderabad | -52.14 | 97.38 | 97.53 | 98.04 | 91.37 |

**Night is margin-negative in every city.** A night store needs about 37 full-fee orders a night to break even. Gurugram and Hyderabad would do about 21-22 if all customers paid the fee.

## 3. The 12 questions

Queries are in Appendix A. All 12 were recomputed separately in pandas (`verify.py`) and match.

| # | Question | Answer |
|---|---|---|
| 1 | Delivered orders | 316,981 |
| 2 | Net GMV since launch | 1. Bengaluru ₹3,21,23,772 · 2. Mumbai ₹2,91,64,027 · 3. Gurugram ₹1,70,17,373 · 4. Hyderabad ₹1,68,15,853 |
| 3 | Night share | 16.89% |
| 4 | AOV | Night ₹475.08 · Day ₹575.30 |
| 5 | On-time | Night 80.31% · Day 66.58% |
| 6 | Contribution per order | Night -₹21.52 · Day ₹97.17 |
| 7 | Worst city per night order | Hyderabad (-₹52.14) |
| 8 | Night repeat rate | 85.72% |
| 9 | Refund rate | Night 2.719% · Day 1.810% |
| 10 | Duplicate rows removed | 3,702 |
| 11 | Raw UTC rows | 102,224 |
| 12 | Night orders per assigned user | Free 0.7467 · Control 0.6501 · lift +14.85% |

## 4. Experiment: free night delivery vs control

**Randomisation.** 21,098 free and 20,902 control; sample-ratio test p = 0.34. Pre-launch orders, GMV and city mix are balanced. Two measures differ slightly: share active before launch (86.8% vs 85.8%, p = 0.002) and account age (254 vs 257 days, p = 0.009). Both standardised differences are about 0.03, and regression adjustment barely changes the results. The fee was applied correctly: ₹0 for free and ₹25 for control at night.

**Effects since launch** (intention-to-treat; per assigned user unless stated; 95% CI on the difference).

| Metric | Free | Control | Difference [95% CI] | p |
|---|---|---|---|---|
| Night conversion | 21.53% | 21.18% | +0.35 pts [-0.43, 1.14] | 0.38 |
| Night orders (frequency) | 0.747 | 0.650 | +0.097 [0.067, 0.126] | <0.001 |
| Day orders | 3.454 | 3.421 | +0.033 [-0.026, 0.091] | 0.28 |
| Night AOV, per order | ₹475.54 | ₹474.54 | +₹0.99 [-4.21, 6.19] | 0.71 |
| Night margin per order | -₹32.93 | -₹8.29 | -₹24.64 [-26.17, -23.10] | <0.001 |
| Total contribution before store cost | ₹364.37 | ₹371.84 | -₹7.47 [-13.77, -1.16] | 0.02 |
| Total contribution, fully loaded | ₹311.96 | ₹326.15 | -₹14.19 [-20.41, -7.96] | <0.001 |

Free delivery bought more night orders from about the same number of night customers, and lost money doing it. The "before store cost" row is the safer one, because spreading a fixed cost per order charges the group that orders more.

**Novelty effect: yes.** The lift fell from +36.6% in week 1 to 0.0% in week 8 (CI -7.5% to +7.4%), a trend of -4.3 points a week (p = 0.002).

![](novelty.png)

**Could this result be wrong?**

- The 14.85% average overstates the lasting effect, and 8 weeks cannot show where it settles.
- Both groups share stores and riders, so one group's demand could affect the other.
- Both groups had night delivery. The test measures the free fee, not night delivery itself.
- Removing a fee that users are used to may not simply reverse the effect.

## 5. What if the fee is charged to everyone?

Modelled from control-group behaviour, per 8 weeks.

| City | Actual | Fee, 4 stores | Fee, 2 stores, all orders kept | Fee, 2 stores, 80% kept |
|---|---|---|---|---|
| Bengaluru | -₹0.18 L | +₹0.73 L | +₹3.30 L | +₹2.13 L |
| Mumbai | -₹0.84 L | -₹0.09 L | +₹2.49 L | +₹1.47 L |
| Gurugram | -₹2.65 L | -₹2.22 L | +₹0.35 L | -₹0.23 L |
| Hyderabad | -₹2.64 L | -₹2.09 L | +₹0.48 L | -₹0.13 L |
| **Total** | **-₹6.32 L** | **-₹3.68 L** | **+₹6.62 L** | **+₹3.24 L** |

The 2-store columns are **assumptions**: nothing in the data shows how many orders survive closing a night store, or whether two stores can handle the load inside the promised time.

## 6. Bonus analyses

**Do night users order more in the day?** No evidence of it. The randomised comparison shows +0.95% day orders (CI about -0.8% to +2.7%). Night users went from 3.45 to 3.44 day orders per 8 weeks, others from 3.40 to 3.44. The second comparison is not randomised.

**4-week night demand forecast.** Weekday pattern × recent 14-day level, by city: about 14,210 night orders in the 28 days after 22 Nov, against 14,280 in the last 28. Holdout error (MAPE, 14 days) is 7.9%, only slightly better than repeating the last week (8.1%). It does not model holidays or a fee change.

![](forecast.png)

## 7. AI judgment

**Where AI helped.** An AI assistant (Claude) profiled the raw files, wrote the cleaning SQL, margin model, experiment tests, forecast, dashboard and the first draft of this report.

**How it was checked.**

- All 12 answers were recomputed in separate pandas code and matched.
- Zero pre-launch night orders confirms the time-zone conversion.
- Refunds matched an original order in all 10,005 cases.
- The dashboard was run with and without filters.

**Where AI was wrong.** Before seeing the data, it warned that leaving out store-nights with zero orders would make night margin look better than it was. The data has no such nights (0 of 896), so that warning had no effect here. Its robustness regression also crashed at first, because a variable named `C` clashed with the formula syntax for categories; it was renamed and rerun. The first draft of the CFO memo also gave the wrong range for the recommended option (-₹0.5 to +₹0.8 lakh instead of +₹0.3 to +₹1.5 lakh); recomputing it from `outputs/scenarios.csv` caught this.

## Appendix A: queries

Cleaning pipeline: `sql/01_clean.sql`.

```sql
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
```
