-- Q1
SELECT COUNT(*) AS delivered_orders FROM delivered_orders;
-- Q2
SELECT city,ROUND(SUM(net_gmv),2) AS net_gmv FROM delivered_orders WHERE since_launch=1 GROUP BY city ORDER BY net_gmv DESC;
-- Q3
SELECT 100.0*SUM(night)/COUNT(*) AS night_share_pct FROM delivered_orders WHERE since_launch=1;
-- Q4
SELECT night,AVG(gmv) AS aov FROM delivered_orders WHERE since_launch=1 GROUP BY night ORDER BY night;
-- Q5
SELECT night,100.0*AVG(on_time) AS on_time_pct FROM delivered_orders WHERE since_launch=1 GROUP BY night ORDER BY night;
-- Q6
-- Contribution margin uses JSON-defined net revenue: 22% * (GMV - discount) + delivery_fee.
-- Linked refunds remain a separate measure and do not reduce net revenue.
WITH a AS (SELECT night,COUNT(*) n,SUM(variable_cm) cm FROM delivered_orders WHERE since_launch=1 GROUP BY night) SELECT night,(cm-CASE WHEN night=1 THEN (SELECT SUM(night_cost) FROM store_nights) ELSE 0 END)/n AS cm_per_order FROM a ORDER BY night;
-- Q7
WITH a AS (SELECT city,COUNT(*) n,SUM(variable_cm) cm FROM delivered_orders WHERE since_launch=1 AND night=1 GROUP BY city),b AS (SELECT city,SUM(night_cost) c FROM store_nights GROUP BY city) SELECT a.city,(a.cm-b.c)/a.n AS cm_per_night_order FROM a JOIN b ON a.city=b.city ORDER BY cm_per_night_order LIMIT 1;
-- Q8
WITH a AS (SELECT customer_id,COUNT(*) n FROM delivered_orders WHERE since_launch=1 AND night=1 GROUP BY customer_id) SELECT 100.0*AVG(CASE WHEN n>=2 THEN 1.0 ELSE 0.0 END) AS night_repeat_pct FROM a;
-- Q9
SELECT night,100.0*SUM(refund_amount)/SUM(gmv) AS refund_rate_pct FROM delivered_orders WHERE since_launch=1 GROUP BY night ORDER BY night;
-- Q10
SELECT COUNT(*)-COUNT(DISTINCT order_id) AS duplicates_removed FROM raw_orders;
-- Q11
SELECT COUNT(*) AS utc_rows FROM raw_orders WHERE created_at LIKE '%Z';
-- Q12
WITH group_metrics AS (
    SELECT experiment_group, AVG(night_orders) AS night_orders_per_assigned_user
    FROM assigned_users GROUP BY experiment_group
), lift AS (
    SELECT 100.0 * (
        MAX(CASE WHEN experiment_group='free_delivery' THEN night_orders_per_assigned_user END) /
        MAX(CASE WHEN experiment_group='control' THEN night_orders_per_assigned_user END) - 1.0
    ) AS lift_pct FROM group_metrics
)
SELECT g.experiment_group, g.night_orders_per_assigned_user, l.lift_pct
FROM group_metrics g CROSS JOIN lift l ORDER BY g.experiment_group;

-- M2_SQL
-- Contribution margin per order by city and four-hour hour band.
-- Fixed night-store cost is charged only to the 00:00-03:59 band and includes every enabled store-night.
WITH source_time AS (
    SELECT order_id, MIN(created_at) AS created_at
    FROM raw_orders GROUP BY order_id
), delivered_with_hour AS (
    SELECT d.city, d.variable_cm,
           CAST(strftime('%H', CASE
               WHEN s.created_at LIKE '%Z' THEN datetime(s.created_at, '+5 hours', '+30 minutes')
               ELSE replace(s.created_at, 'T', ' ')
           END) AS INTEGER) AS hour
    FROM delivered_orders d
    JOIN source_time s ON s.order_id=d.order_id
    WHERE d.since_launch=1
), hourly AS (
    SELECT city,
           CASE WHEN hour BETWEEN 0 AND 3 THEN '00-04 Night'
                WHEN hour BETWEEN 4 AND 7 THEN '04-08'
                WHEN hour BETWEEN 8 AND 11 THEN '08-12'
                WHEN hour BETWEEN 12 AND 15 THEN '12-16'
                WHEN hour BETWEEN 16 AND 19 THEN '16-20'
                ELSE '20-24' END AS hour_band,
           COUNT(*) AS orders,
           SUM(variable_cm) AS variable_cm
    FROM delivered_with_hour
    GROUP BY city, hour_band
), fixed AS (
    SELECT city, SUM(night_cost) AS night_fixed_cost
    FROM store_nights GROUP BY city
)
SELECT h.city, h.hour_band, h.orders, ROUND(h.variable_cm,2) AS variable_cm,
       ROUND(CASE WHEN h.hour_band='00-04 Night' THEN f.night_fixed_cost ELSE 0 END,2) AS fixed_cost,
       ROUND((h.variable_cm - CASE WHEN h.hour_band='00-04 Night' THEN f.night_fixed_cost ELSE 0 END)/h.orders,2) AS contribution_margin_per_order
FROM hourly h JOIN fixed f ON f.city=h.city
ORDER BY h.city, CASE h.hour_band WHEN '00-04 Night' THEN 0 WHEN '04-08' THEN 1 WHEN '08-12' THEN 2 WHEN '12-16' THEN 3 WHEN '16-20' THEN 4 ELSE 5 END;
