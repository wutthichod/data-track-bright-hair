-- 08_campaigns.sql
-- "Past campaigns" page: one row per campaign that was used at least 30 times,
-- and how the customers who used it behaved afterwards.
-- All comparisons are against customers WITHOUT a promotion in the same month and gender
-- (and, for returning customers, the same visit number band). Associations, not causes.

CREATE OR REPLACE TABLE campaign_catalog AS
WITH u AS (
    SELECT * FROM src.mart.fct_promo_use
    WHERE campaign_clean IS NOT NULL
      AND coalesce(campaign_goal, 'other') <> 'other'
      AND bill_date <= getvariable('as_of')
)
SELECT
    dense_rank() OVER (ORDER BY count(*) DESC, campaign_clean)           AS campaign_id,
    campaign_clean                                                      AS name,
    any_value(campaign_family)                                          AS family,
    any_value(campaign_goal)                                            AS goal,
    min(bill_date)                                                      AS first_used,
    max(bill_date)                                                      AS last_used,
    count(*)                                                            AS uses,
    count(DISTINCT customer_id)                                         AS customers,
    sum(discount_thb)                                                   AS discount_thb,
    sum(discount_thb) / nullif(sum(bill_total_thb + discount_thb), 0)   AS discount_rate,
    avg(bill_total_thb)                                                 AS avg_bill,
    count(*) FILTER (WHERE visit_no = 1)                                AS first_visit_uses
FROM u
GROUP BY campaign_clean
HAVING count(*) >= 30;

CREATE OR REPLACE TABLE campaign_monthly AS
SELECT c.campaign_id,
       date_trunc('month', u.bill_date)::DATE AS month,
       count(*)                               AS uses,
       sum(u.discount_thb)                    AS discount_thb
FROM src.mart.fct_promo_use u
JOIN campaign_catalog c ON c.name = u.campaign_clean
WHERE u.bill_date <= getvariable('as_of')
GROUP BY ALL;

-- Who used it, vs all bills in the last 2 years (campaign_id = 0).
CREATE OR REPLACE TABLE campaign_who AS
WITH u AS (
    SELECT c.campaign_id, d.gender, d.age_band,
           CASE WHEN u.visit_no IS NULL THEN 'unknown' WHEN u.visit_no = 1 THEN 'new' ELSE 'returning' END AS visit
    FROM src.mart.fct_promo_use u
    JOIN campaign_catalog c ON c.name = u.campaign_clean
    LEFT JOIN src.mart.dim_customer d USING (customer_id)
),
a AS (
    SELECT 0 AS campaign_id, d.gender, d.age_band,
           CASE WHEN b.visit_no = 1 THEN 'new' ELSE 'returning' END AS visit
    FROM src.mart.fct_bill b
    JOIN src.mart.dim_customer d USING (customer_id)
    WHERE b.bill_date > getvariable('as_of') - 730 AND NOT b.dq_zero_value
),
x AS (SELECT * FROM u UNION ALL SELECT * FROM a)
SELECT campaign_id, 'gender' AS dim, coalesce(gender, 'unknown') AS level, count(*) AS n FROM x GROUP BY ALL
UNION ALL
SELECT campaign_id, 'age', coalesce(age_band, 'unknown'), count(*) FROM x GROUP BY ALL
UNION ALL
SELECT campaign_id, 'visit', visit, count(*) FROM x GROUP BY ALL;

-- New customers whose FIRST visit used the campaign: back within 90 days?
CREATE OR REPLACE TABLE campaign_effect_new AS
WITH fc AS (
    SELECT customer_id, gender,
           date_trunc('month', first_visit_date)::DATE AS cohort,
           coalesce(days_to_second_visit <= 90, false) AS ret
    FROM src.mart.dim_customer
    WHERE NOT is_warmup AND NOT coalesce(dq_first_visit_unreliable, false)
      AND gender IN ('M', 'F')
      AND first_visit_date <= getvariable('as_of') - 90
),
fp AS (
    SELECT u.customer_id, c.campaign_id, sum(u.discount_thb) AS disc
    FROM src.mart.fct_promo_use u
    JOIN campaign_catalog c ON c.name = u.campaign_clean
    WHERE u.visit_no = 1 AND u.customer_id IS NOT NULL
    GROUP BY ALL
),
anyp AS (
    SELECT DISTINCT customer_id FROM src.mart.fct_promo_use WHERE visit_no = 1 AND customer_id IS NOT NULL
),
base AS (
    SELECT fc.cohort, fc.gender, avg(fc.ret::INTEGER) AS b
    FROM fc LEFT JOIN anyp USING (customer_id)
    WHERE anyp.customer_id IS NULL
    GROUP BY ALL
),
x AS (SELECT fp.campaign_id, fp.disc, fc.* FROM fc JOIN fp USING (customer_id))
SELECT x.campaign_id,
       count(*)                                   AS n,
       avg(x.ret::INTEGER)                        AS rate,
       avg(base.b)                                AS expected,
       avg(x.ret::INTEGER) - avg(base.b)          AS lift,
       1.96 * sqrt(avg(x.ret::INTEGER) * (1 - avg(x.ret::INTEGER)) / count(*)) AS margin,
       sum(x.disc)                                AS discount_thb
FROM x LEFT JOIN base USING (cohort, gender)
GROUP BY x.campaign_id;

-- Returning customers (visit 2+) who used the campaign: came again within 90 days?
CREATE OR REPLACE TABLE campaign_effect_return AS
WITH b AS (
    SELECT bill_id, customer_id, bill_date, visit_no, coalesce(has_promo, false) AS has_promo,
           lead(days_since_prev_visit) OVER (PARTITION BY customer_id ORDER BY bill_date, bill_id) AS gap_next
    FROM src.mart.fct_bill
    WHERE customer_id IS NOT NULL AND NOT dq_zero_value
),
v AS (
    SELECT b.*, d.gender,
           date_trunc('month', b.bill_date)::DATE AS month,
           CASE WHEN b.visit_no = 2 THEN '2' WHEN b.visit_no <= 4 THEN '3-4' ELSE '5+' END AS vb,
           coalesce(b.gap_next > 0 AND b.gap_next <= 90, false) AS ret
    FROM b JOIN src.mart.dim_customer d USING (customer_id)
    WHERE b.visit_no >= 2 AND d.gender IN ('M', 'F')
      AND b.bill_date >= DATE '2023-02-01'
      AND b.bill_date <= getvariable('as_of') - 90
),
base AS (SELECT month, gender, vb, avg(ret::INTEGER) AS bse FROM v WHERE NOT has_promo GROUP BY ALL),
x AS (
    SELECT DISTINCT c.campaign_id, v.bill_id, v.month, v.gender, v.vb, v.ret
    FROM v
    JOIN src.mart.fct_promo_use u USING (bill_id)
    JOIN campaign_catalog c ON c.name = u.campaign_clean
)
SELECT x.campaign_id,
       count(*)                            AS n,
       avg(x.ret::INTEGER)                 AS rate,
       avg(base.bse)                       AS expected,
       avg(x.ret::INTEGER) - avg(base.bse) AS lift,
       1.96 * sqrt(avg(x.ret::INTEGER) * (1 - avg(x.ret::INTEGER)) / count(*)) AS margin
FROM x LEFT JOIN base USING (month, gender, vb)
GROUP BY x.campaign_id;

-- Bill size: campaign bills vs bills without a promotion in the same month.
CREATE OR REPLACE TABLE campaign_effect_spend AS
WITH nb AS (
    SELECT date_trunc('month', bill_date)::DATE AS month, avg(total_thb) AS avg_bill
    FROM src.mart.fct_bill
    WHERE NOT dq_zero_value AND NOT coalesce(has_promo, false)
    GROUP BY 1
),
x AS (
    SELECT c.campaign_id, u.bill_total_thb, date_trunc('month', u.bill_date)::DATE AS month
    FROM src.mart.fct_promo_use u
    JOIN campaign_catalog c ON c.name = u.campaign_clean
)
SELECT x.campaign_id, avg(x.bill_total_thb) AS avg_bill, avg(nb.avg_bill) AS expected_bill
FROM x LEFT JOIN nb USING (month)
GROUP BY x.campaign_id;
