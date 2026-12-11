-- 09_campaign_value.sql
-- Plain facts about money and customers for each campaign: no comparison with anyone.
-- Revenue = what the bills that used the campaign paid (after discount), each bill counted once.

CREATE OR REPLACE TABLE campaign_revenue_monthly AS
WITH b AS (
    SELECT DISTINCT cc.campaign_id, u.bill_id, u.bill_date, u.bill_total_thb
    FROM src.mart.fct_promo_use u
    JOIN campaign_catalog cc ON cc.name = u.campaign_clean
    WHERE u.bill_date <= getvariable('as_of')
),
d AS (
    SELECT cc.campaign_id, date_trunc('month', u.bill_date)::DATE AS month, sum(u.discount_thb) AS discount_thb
    FROM src.mart.fct_promo_use u
    JOIN campaign_catalog cc ON cc.name = u.campaign_clean
    WHERE u.bill_date <= getvariable('as_of')
    GROUP BY ALL
)
SELECT b.campaign_id, date_trunc('month', b.bill_date)::DATE AS month,
       count(*) AS bills, sum(b.bill_total_thb) AS revenue_thb, any_value(d.discount_thb) AS discount_thb
FROM b
LEFT JOIN d ON d.campaign_id = b.campaign_id AND d.month = date_trunc('month', b.bill_date)::DATE
GROUP BY ALL;

CREATE OR REPLACE TABLE campaign_revenue AS
WITH nc AS (
    SELECT DISTINCT cc.campaign_id, u.customer_id
    FROM src.mart.fct_promo_use u
    JOIN campaign_catalog cc ON cc.name = u.campaign_clean
    WHERE u.visit_no = 1 AND u.customer_id IS NOT NULL AND u.bill_date <= getvariable('as_of')
),
ncs AS (
    SELECT nc.campaign_id,
           count(*) AS new_customers,
           count(*) FILTER (WHERE d.days_to_second_visit IS NOT NULL) AS new_returned
    FROM nc JOIN src.mart.dim_customer d USING (customer_id)
    GROUP BY ALL
)
SELECT m.campaign_id,
       sum(m.bills)        AS bills,
       sum(m.revenue_thb)  AS revenue_thb,
       sum(m.discount_thb) AS discount_thb,
       coalesce(any_value(ncs.new_customers), 0) AS new_customers,
       coalesce(any_value(ncs.new_returned), 0)  AS new_returned
FROM campaign_revenue_monthly m
LEFT JOIN ncs USING (campaign_id)
GROUP BY m.campaign_id;
