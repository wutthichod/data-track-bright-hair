-- 07_trend.sql
-- Fixed chart set for the "Current trend" page (same charts as the EDA slides).

-- New customers per open day, by year and month (seasonality; slide "Seasonal New Customer Count").
-- Uses the cleaned flag that leaves out the launch period and the POS bug weeks.
CREATE OR REPLACE TABLE trend_new_per_day AS
SELECT year(date)                          AS year,
       month(date)                         AS month,
       sum(new_customers)::DOUBLE / count(*) AS per_day,
       count(*)                            AS days
FROM src.mart.daily_features
WHERE use_for_new_customer_model
  AND date >= DATE '2023-01-01'
  AND date <= getvariable('as_of')
GROUP BY ALL
HAVING count(*) >= 10;

-- Ad spend vs new customers, 3-month average, 2024 average = 100 (slide "More ads, fewer new customers").
CREATE OR REPLACE TABLE trend_ads_vs_new AS
WITH m AS (
    SELECT month, new_customers, ads_thb FROM acq_monthly
    WHERE complete AND month >= DATE '2024-01-01'
),
r AS (
    SELECT month,
           avg(new_customers) OVER w AS nc3,
           avg(ads_thb)       OVER w AS ads3,
           count(ads_thb)     OVER w AS n_ads
    FROM m
    WINDOW w AS (ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)
),
b AS (SELECT avg(new_customers) AS nc, avg(ads_thb) AS ads FROM m WHERE year(month) = 2024)
SELECT r.month,
       100 * r.nc3 / b.nc                                  AS new_idx,
       CASE WHEN r.n_ads = 3 THEN 100 * r.ads3 / b.ads END AS ads_idx
FROM r, b
ORDER BY r.month;

-- Rolling 12-month revenue, bills and average bill vs 2023 (slide "Growth From Bigger Bills").
CREATE OR REPLACE TABLE trend_growth AS
WITH m AS (
    SELECT month, revenue, bills FROM series_monthly WHERE complete AND month >= DATE '2023-01-01'
),
r AS (
    SELECT month,
           sum(revenue) OVER w AS rev12,
           sum(bills)   OVER w AS bills12,
           count(*)     OVER w AS n
    FROM m
    WINDOW w AS (ORDER BY month ROWS BETWEEN 11 PRECEDING AND CURRENT ROW)
),
b AS (SELECT sum(revenue) AS rev, sum(bills) AS bills FROM m WHERE year(month) = 2023)
SELECT r.month,
       r.rev12 / b.rev - 1                                AS revenue_chg,
       r.bills12 / b.bills - 1                            AS bills_chg,
       (r.rev12 / r.bills12) / (b.rev / b.bills) - 1      AS avg_bill_chg
FROM r, b
WHERE r.n = 12
ORDER BY r.month;

-- Share of bills vs share of revenue by main service, last 12 months (slide "Haircuts Drive Traffic").
CREATE OR REPLACE TABLE trend_category_share AS
WITH b AS (
    SELECT coalesce(nullif(trim(main_category), ''), 'OTHER') AS cat, total_thb
    FROM src.mart.fct_bill
    WHERE NOT dq_zero_value AND bill_date > getvariable('as_of') - 365
)
SELECT cat,
       count(*) / sum(count(*)) OVER ()             AS bills_share,
       sum(total_thb) / sum(sum(total_thb)) OVER () AS revenue_share
FROM b
GROUP BY cat
ORDER BY bills_share DESC;

-- What new customers do on their first visit, by month.
CREATE OR REPLACE TABLE trend_first_bill_mix AS
WITH f AS (
    SELECT date_trunc('month', bill_date)::DATE AS month,
           CASE WHEN main_category = 'HAIR CUT' THEN 'cut'
                WHEN main_category IN ('COLOR', 'PERM', 'TEXTURING', 'BLEACHING', 'KERATIN') THEN 'chem'
                ELSE 'other' END AS grp
    FROM src.mart.fct_bill
    WHERE visit_no = 1
      AND NOT coalesce(dq_first_visit_unreliable, false)
      AND bill_date >= DATE '2023-02-01'
      AND bill_date <= getvariable('as_of')
)
SELECT month,
       count(*)                       AS n,
       avg((grp = 'cut')::INTEGER)    AS cut,
       avg((grp = 'chem')::INTEGER)   AS chem,
       avg((grp = 'other')::INTEGER)  AS other
FROM f
GROUP BY month
ORDER BY month;
