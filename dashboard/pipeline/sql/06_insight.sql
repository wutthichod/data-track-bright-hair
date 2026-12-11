-- 06_insight.sql
-- For the Insight page (two tabs: second visits, new customers & campaigns).
-- gender = 'ALL' rows let the page filter without recomputing.

CREATE OR REPLACE TEMP MACRO wilson_lo(r, n) AS
    ((r / n + 1.9208 / n - 1.96 * sqrt((r / n) * (1 - r / n) / n + 0.9604 / (n * n))) / (1 + 3.8416 / n));
CREATE OR REPLACE TEMP MACRO wilson_hi(r, n) AS
    ((r / n + 1.9208 / n + 1.96 * sqrt((r / n) * (1 - r / n) / n + 0.9604 / (n * n))) / (1 + 3.8416 / n));

-- ---------- tab 1: second visits ----------

-- % of each first-visit month who came back within 30 / 60 / 90 / 180 / 365 days.
CREATE OR REPLACE TABLE cohort_curve AS
WITH c AS (
    SELECT gender, date_trunc('month', first_visit_date)::DATE AS cohort, days_to_second_visit AS d
    FROM src.mart.dim_customer
    WHERE NOT is_warmup AND NOT coalesce(dq_first_visit_unreliable, false)
      AND gender IN ('M', 'F') AND first_visit_date <= getvariable('as_of')
),
g AS (SELECT cohort, gender, d FROM c UNION ALL SELECT cohort, 'ALL', d FROM c),
h AS (SELECT unnest([30, 60, 90, 180, 365]) AS horizon)
SELECT g.cohort, g.gender, h.horizon,
       count(*)                                  AS n,
       count(*) FILTER (WHERE g.d <= h.horizon)  AS returned,
       last_day(g.cohort) + h.horizon <= getvariable('as_of') AS mature
FROM g CROSS JOIN h
GROUP BY g.cohort, g.gender, h.horizon;

-- Cumulative share back for a 2nd visit by day since the first visit (customers with >= 1 year follow-up).
CREATE OR REPLACE TABLE return_curve AS
WITH c AS (
    SELECT gender, days_to_second_visit AS d
    FROM src.mart.dim_customer
    WHERE NOT is_warmup AND NOT coalesce(dq_first_visit_unreliable, false)
      AND gender IN ('M', 'F') AND first_visit_date <= getvariable('as_of') - 365
),
days AS (SELECT unnest(range(0, 372, 7)) AS day)
SELECT c.gender, days.day,
       count(*) FILTER (WHERE c.d <= days.day) / count(*) AS pct,
       count(*) AS n
FROM c CROSS JOIN days
GROUP BY c.gender, days.day
ORDER BY c.gender, days.day;

-- Second visit within 365 days by what happened on the first visit.
CREATE OR REPLACE TABLE second_visit_drivers AS
WITH fb AS (
    SELECT customer_id, main_category, has_promo FROM src.mart.fct_bill WHERE visit_no = 1
),
c AS (
    SELECT c.gender,
           coalesce(c.days_to_second_visit <= 365, false) AS ret,
           CASE c.first_request_tag WHEN 'R' THEN 'ระบุช่าง' WHEN 'N' THEN 'ไม่ระบุช่าง' END AS f_request,
           CASE WHEN fb.main_category = 'HAIR CUT' THEN 'ตัดผม'
                WHEN fb.main_category IN ('COLOR', 'PERM', 'TEXTURING', 'BLEACHING', 'KERATIN') THEN 'งานเคมี (สี ดัด ยืด ฟอก)'
                WHEN fb.main_category IS NULL THEN NULL
                ELSE 'บริการอื่น' END AS f_service,
           CASE WHEN fb.has_promo THEN 'ใช้ส่วนลด' WHEN fb.has_promo = false THEN 'ไม่ใช้ส่วนลด' END AS f_promo,
           CASE WHEN c.first_campaign_family = 'member_signup' THEN 'สมัครสมาชิกครั้งแรก' ELSE 'ไม่ได้สมัคร' END AS f_member,
           c.age_band AS f_age
    FROM src.mart.dim_customer c
    LEFT JOIN fb USING (customer_id)
    WHERE NOT c.is_warmup AND NOT coalesce(c.dq_first_visit_unreliable, false)
      AND c.gender IN ('M', 'F') AND c.first_visit_date <= getvariable('as_of') - 365
),
long AS (
    SELECT gender, ret, 'request' AS factor, f_request AS level FROM c
    UNION ALL SELECT gender, ret, 'service', f_service FROM c
    UNION ALL SELECT gender, ret, 'promo',   f_promo   FROM c
    UNION ALL SELECT gender, ret, 'member',  f_member  FROM c
    UNION ALL SELECT gender, ret, 'age',     f_age     FROM c
),
allg AS (SELECT * FROM long UNION ALL SELECT 'ALL', ret, factor, level FROM long),
agg AS (
    SELECT gender, factor, level, count(*) AS n, count(*) FILTER (WHERE ret) AS returned
    FROM allg WHERE level IS NOT NULL
    GROUP BY gender, factor, level
    HAVING count(*) >= 30
)
SELECT *, returned / n AS rate, wilson_lo(returned, n) AS lo, wilson_hi(returned, n) AS hi,
       CASE level WHEN '<20' THEN 1 WHEN '20-24' THEN 2 WHEN '25-29' THEN 3 WHEN '30-39' THEN 4 WHEN '40+' THEN 5 ELSE 0 END AS level_order
FROM agg;

-- ---------- tab 2: new customers & campaigns ----------

CREATE OR REPLACE TABLE acq_monthly AS
SELECT s.month, s.complete, s.new_customers,
       mc.total_ads_thb                               AS ads_thb,
       coalesce(mc.ads_is_estimated, false)           AS ads_estimated,
       mc.total_ads_thb / nullif(s.new_customers, 0)  AS ads_per_new
FROM series_monthly s
LEFT JOIN src.mart.monthly_channels mc ON mc.month = s.month
WHERE s.month >= DATE '2023-02-01'
ORDER BY s.month;

-- Last 12 complete months vs the 12 before.
CREATE OR REPLACE TABLE kpi_acquisition AS
WITH m AS (SELECT * FROM acq_monthly WHERE complete),
last AS (SELECT max(month) AS mx FROM m),
p AS (
    SELECT CASE WHEN m.month > last.mx - INTERVAL 12 MONTH THEN 'cur'
                WHEN m.month > last.mx - INTERVAL 24 MONTH THEN 'prev' END AS period, m.*
    FROM m, last
)
SELECT period,
       min(month)                                                   AS from_month,
       max(month)                                                   AS to_month,
       sum(new_customers)                                           AS new_customers,
       sum(ads_thb)                                                 AS ads_thb,
       count(ads_thb)                                               AS ads_months,
       sum(ads_thb) / sum(new_customers) FILTER (WHERE ads_thb IS NOT NULL) AS ads_per_new
FROM p WHERE period IS NOT NULL
GROUP BY period;

CREATE OR REPLACE TABLE booking_share_yearly AS
SELECT year(month)                                   AS year,
       sum(booking_line)        / sum(booking_total) AS line,
       sum(booking_ig_fb)       / sum(booking_total) AS ig_fb,
       sum(booking_phone)       / sum(booking_total) AS phone,
       sum(booking_walk_in)     / sum(booking_total) AS walk_in,
       sum(booking_via_stylist) / sum(booking_total) AS stylist,
       avg(booking_coverage)                         AS coverage,
       count(*)                                      AS months
FROM src.mart.monthly_channels
WHERE month >= DATE '2023-01-01' AND month <= getvariable('as_of') AND booking_total > 0
GROUP BY 1 ORDER BY 1;

CREATE OR REPLACE TABLE source_labels AS
SELECT * FROM (VALUES
    ('campaign', 'none',            'ไม่ใช้แคมเปญ'),
    ('campaign', 'member_signup',   'ส่วนลดสมัครสมาชิก (ตัดผม 10%)'),
    ('campaign', 'manual',          'ส่วนลดที่พนักงานใส่เอง'),
    ('campaign', 'storewide_pct',   'ส่วนลดทั้งร้าน 5%'),
    ('campaign', 'service_pct',     'ส่วนลดเฉพาะบริการ'),
    ('campaign', 'discount_coupon', 'คูปองส่วนลด ทำสี/เคราติน'),
    ('campaign', 'referral',        'ชวนเพื่อน'),
    ('campaign', 'package',         'แพ็กเกจ'),
    ('campaign', 'birthday',        'โปรวันเกิด'),
    ('platform', 'cunex',           'CUNEX'),
    ('platform', 'muvmi',           'MuvMi'),
    ('platform', 'gowabi',          'Gowabi')
) AS t(kind, source, label_th);

-- New customers brought by each campaign / platform and how many came back within 180 days,
-- vs "expected" = no-campaign customers of the same first-visit month and gender.
CREATE OR REPLACE TABLE source_effect AS
WITH c AS (
    SELECT gender, date_trunc('month', first_visit_date)::DATE AS cohort,
           coalesce(days_to_second_visit <= 180, false) AS ret,
           first_campaign_family AS fam, first_platform AS plat
    FROM src.mart.dim_customer
    WHERE NOT is_warmup AND NOT coalesce(dq_first_visit_unreliable, false)
      AND gender IN ('M', 'F')
      AND first_visit_date >= DATE '2024-01-01'
      AND first_visit_date <= getvariable('as_of') - 180
),
base AS (
    SELECT cohort, gender, avg(ret::INTEGER) AS b FROM c WHERE fam IS NULL GROUP BY cohort, gender
),
rows_ AS (
    SELECT 'campaign' AS kind, coalesce(fam, 'none') AS source, gender, cohort, ret FROM c
    UNION ALL
    SELECT 'platform', plat, gender, cohort, ret FROM c WHERE plat IS NOT NULL
),
allg AS (
    SELECT kind, source, gender AS g, gender, cohort, ret FROM rows_
    UNION ALL
    SELECT kind, source, 'ALL', gender, cohort, ret FROM rows_
)
SELECT a.kind, a.source, coalesce(l.label_th, a.source) AS label_th, a.g AS gender,
       count(*)                                 AS n,
       avg(a.ret::INTEGER)                      AS rate,
       avg(base.b)                              AS expected,
       avg(a.ret::INTEGER) - avg(base.b)        AS lift,
       1.96 * sqrt(avg(a.ret::INTEGER) * (1 - avg(a.ret::INTEGER)) / count(*)) AS margin
FROM allg a
LEFT JOIN base ON base.cohort = a.cohort AND base.gender = a.gender
LEFT JOIN source_labels l ON l.kind = a.kind AND l.source = a.source
GROUP BY a.kind, a.source, l.label_th, a.g
HAVING count(*) >= 30;
