-- 06_mart.sql : analysis-ready tables. Reads stg only. Rows are never dropped;
-- problem rows carry dq_* flags and each analysis decides what to exclude.
--   mart.fct_bill          1 row = 1 bill            (everything else builds on it)
--   mart.fct_promo_use     1 row = 1 promotion use   (goal 1: campaigns)
--   mart.dim_customer      1 row = 1 customer        (goal 1: return rate)
--   mart.daily_features    1 row = 1 calendar day    (goal 2: outside factors)
--   mart.monthly_channels  1 row = 1 month           (goal 1: platforms / channels)
--   mart.mkt_link_performance / mkt_booking_channel / mkt_signup_source / mkt_promo_followup
--                          Bright Hub 2026 aggregates (goal 1); see docs/mart_hub_marketing.md
-- Study period: 2022-08-01 .. 2026-10-31.
CREATE SCHEMA IF NOT EXISTS mart;
BEGIN TRANSACTION;

CREATE OR REPLACE TEMP MACRO study_end() AS DATE '2026-10-31';

-- ── helpers (TEMP: not saved) ─────────────────────────────────────────
-- Bill-level quality flags, pivoted from stg.dq_issues (record_key = bill_id)
CREATE OR REPLACE TEMP TABLE bill_dq AS
SELECT record_key AS bill_id,
  bool_or(rule_id IN ('KI01','KI03')) AS dq_first_visit_unreliable,  -- KI01 POS bug window, KI03 warm-up
  bool_or(rule_id = 'KI02')           AS dq_n_tag_incomplete,
  bool_or(rule_id = 'K07')            AS dq_no_items,
  bool_or(rule_id = 'R02')            AS dq_item_count_mismatch,
  bool_or(rule_id = 'V01')            AS dq_hour_outside,
  bool_or(rule_id = 'V04')            AS dq_duration_bad,
  bool_or(rule_id = 'V11')            AS dq_zero_value,
  bool_or(rule_id = 'KI06')           AS dq_dedup_fixed
FROM stg.dq_issues
WHERE rule_id IN ('KI01','KI02','KI03','K07','R02','V01','V04','V11','KI06')
GROUP BY 1;

-- Platform per bill: platform_map patterns on item name, item category, campaign
CREATE OR REPLACE TEMP TABLE bill_platform AS
SELECT bill_id, min(platform) AS platform, count(DISTINCT platform) AS n_platforms
FROM (
  SELECT i.bill_id, p.platform FROM stg.bill_items i
    JOIN stg.platform_map p ON p.match_field = 'item'     AND i.item ILIKE p.pattern
  UNION ALL
  SELECT i.bill_id, p.platform FROM stg.bill_items i
    JOIN stg.platform_map p ON p.match_field = 'category' AND i.category_raw ILIKE p.pattern
  UNION ALL
  SELECT r.bill_id, p.platform FROM stg.promotions r
    JOIN stg.platform_map p ON p.match_field = 'campaign' AND r.campaign ILIKE p.pattern
)
GROUP BY 1;

-- Promotion summary per bill + main campaign (largest discount; tie -> first row)
CREATE OR REPLACE TEMP TABLE bill_promo AS
SELECT bill_id,
  count(*)                                   AS n_promos,
  sum(discount_thb)                          AS promo_discount_thb,
  arg_min(campaign, (-discount_thb, promo_use_id)) AS campaign
FROM stg.promotions
GROUP BY 1;

-- ── 6.1 fct_bill ──────────────────────────────────────────────────────
CREATE OR REPLACE TABLE mart.fct_bill AS
WITH seq AS (
  SELECT bill_id,
    row_number() OVER w                              AS visit_no,
    bill_date - lag(bill_date) OVER w                AS days_since_prev_visit
  FROM stg.bills
  WHERE customer_id IS NOT NULL
  WINDOW w AS (PARTITION BY customer_id ORDER BY bill_date, hour, bill_id)
)
SELECT
  b.bill_id, b.bill_date, b.bill_month, b.weekday, b.hour, b.duration_min,
  b.staff_code, b.staff_type, b.request_tag, b.customer_id, b.has_customer_id,
  b.total_thb, b.discount_thb, b.gross_thb,
  b.main_service, b.main_category, b.item_count, b.has_student_item, b.has_foreigner_tag,
  -- visit sequence (calculated from bills; POS flag kept for comparison)
  s.visit_no,
  coalesce(s.visit_no = 1, false)                    AS is_first_visit_calc,
  b.is_first_visit                                   AS is_first_visit_pos,
  s.days_since_prev_visit,
  -- promotions
  coalesce(p.n_promos, 0)                            AS n_promos,
  coalesce(p.promo_discount_thb, 0)                  AS promo_discount_thb,
  p.campaign IS NOT NULL                             AS has_promo,
  p.campaign, m.campaign_clean, m.campaign_family, m.campaign_goal,
  -- platform (pattern match; NULL = not identifiable from the bill)
  pl.platform,
  -- quality flags
  coalesce(q.dq_first_visit_unreliable, false)       AS dq_first_visit_unreliable,
  coalesce(q.dq_n_tag_incomplete, false)             AS dq_n_tag_incomplete,
  coalesce(q.dq_no_items, false)                     AS dq_no_items,
  coalesce(q.dq_item_count_mismatch, false)          AS dq_item_count_mismatch,
  coalesce(q.dq_hour_outside, false)                 AS dq_hour_outside,
  coalesce(q.dq_duration_bad, false)                 AS dq_duration_bad,
  coalesce(q.dq_zero_value, false)                   AS dq_zero_value,
  coalesce(q.dq_dedup_fixed, false)                  AS dq_dedup_fixed
FROM stg.bills b
LEFT JOIN seq s            USING (bill_id)
LEFT JOIN bill_promo p     USING (bill_id)
LEFT JOIN stg.campaign_map m ON m.campaign = p.campaign
LEFT JOIN bill_platform pl USING (bill_id)
LEFT JOIN bill_dq q        USING (bill_id);

-- ── 6.2 fct_promo_use ─────────────────────────────────────────────────
CREATE OR REPLACE TABLE mart.fct_promo_use AS
SELECT
  r.promo_use_id, r.bill_id, f.bill_date, f.bill_month, f.customer_id,
  r.kind, r.kind_th, r.action, r.campaign, r.campaign_raw, r.member_tier,
  m.campaign_clean, m.campaign_family, m.campaign_goal,
  r.discount_thb,
  f.total_thb AS bill_total_thb, f.staff_type, f.request_tag,
  f.visit_no, f.is_first_visit_calc, f.is_first_visit_pos, f.dq_first_visit_unreliable,
  pc.platform AS platform                      -- from the campaign name only
FROM stg.promotions r
JOIN mart.fct_bill f USING (bill_id)
LEFT JOIN stg.campaign_map m ON m.campaign = r.campaign
LEFT JOIN (SELECT DISTINCT ON (pattern) pattern, platform FROM stg.platform_map
           WHERE match_field = 'campaign') pc ON r.campaign ILIKE pc.pattern;

-- ── 6.3 dim_customer ──────────────────────────────────────────────────
CREATE OR REPLACE TABLE mart.dim_customer AS
WITH v AS (
  SELECT customer_id,
    min(bill_date) AS first_visit_date, max(bill_date) AS last_visit_date,
    count(*) AS n_visits, sum(total_thb) AS total_spend_thb
  FROM mart.fct_bill WHERE customer_id IS NOT NULL GROUP BY 1
),
first_bill AS (
  SELECT * FROM mart.fct_bill WHERE visit_no = 1
),
second AS (
  SELECT f.customer_id,
    min(b.bill_date) FILTER (WHERE b.bill_date > f.bill_date) AS second_visit_date
  FROM first_bill f JOIN mart.fct_bill b USING (customer_id)
  GROUP BY 1
)
SELECT
  c.customer_id, c.gender, c.age_band, c.member_tier, c.in_crm,
  v.first_visit_date, v.last_visit_date,
  coalesce(v.n_visits, 0)                    AS n_visits,
  coalesce(v.total_spend_thb, 0)             AS total_spend_thb,
  fb.campaign                                AS first_campaign,
  fb.campaign_family                         AS first_campaign_family,
  fb.campaign_goal                           AS first_campaign_goal,
  fb.platform                                AS first_platform,
  fb.request_tag                             AS first_request_tag,
  fb.total_thb                               AS first_bill_thb,
  s.second_visit_date - v.first_visit_date   AS days_to_second_visit,
  coalesce(s.second_visit_date - v.first_visit_date <= 60, false) AS returned_60d,
  coalesce(s.second_visit_date - v.first_visit_date <= 90, false) AS returned_90d,
  v.first_visit_date < DATE '2023-02-01'                AS is_warmup,        -- KI03
  v.first_visit_date > study_end() - INTERVAL 60 DAY    AS is_censored_60d,  -- can't see 60 days ahead
  v.first_visit_date > study_end() - INTERVAL 90 DAY    AS is_censored_90d,
  coalesce(fb.dq_first_visit_unreliable, false)         AS dq_first_visit_unreliable
FROM stg.customers c
LEFT JOIN v          USING (customer_id)
LEFT JOIN first_bill fb USING (customer_id)
LEFT JOIN second s   USING (customer_id);

-- ── 6.4 daily_features ────────────────────────────────────────────────
CREATE OR REPLACE TABLE mart.daily_features AS
WITH bills_day AS (
  SELECT bill_date AS date,
    count(*)                                         AS bills,
    sum(total_thb)                                   AS revenue_thb,
    sum(discount_thb)                                AS discount_thb,
    count(DISTINCT customer_id)                      AS customers,
    count(*) FILTER (WHERE has_customer_id)          AS bills_with_customer_id,
    count(*) FILTER (WHERE is_first_visit_calc)      AS new_customers,
    count(*) FILTER (WHERE is_first_visit_pos)       AS new_customers_pos,
    count(*) FILTER (WHERE request_tag = 'R')        AS bills_requested,
    count(*) FILTER (WHERE request_tag = 'N')        AS bills_non_requested,
    count(*) FILTER (WHERE has_student_item)         AS bills_student,
    count(*) FILTER (WHERE platform IS NOT NULL)     AS bills_platform
  FROM mart.fct_bill GROUP BY 1
),
promo_day AS (
  SELECT bill_date AS date,
    count(*)                                               AS promo_uses,
    sum(discount_thb)                                      AS promo_discount_thb,
    count(*) FILTER (WHERE campaign_goal = 'acquisition')  AS promo_acquisition,
    count(*) FILTER (WHERE campaign_goal = 'retention')    AS promo_retention,
    count(*) FILTER (WHERE campaign_goal = 'traffic')      AS promo_traffic,
    count(*) FILTER (WHERE campaign_goal = 'upsell')       AS promo_upsell,
    count(*) FILTER (WHERE campaign_goal NOT IN ('acquisition','retention','traffic','upsell')) AS promo_other
  FROM mart.fct_promo_use GROUP BY 1
)
SELECT
  e.date,
  coalesce(b.bills, 0)                       AS bills,
  coalesce(b.revenue_thb, 0)                 AS revenue_thb,
  b.revenue_thb / NULLIF(b.bills, 0)         AS avg_bill_thb,
  coalesce(b.discount_thb, 0)                AS discount_thb,
  coalesce(b.customers, 0)                   AS customers,
  coalesce(b.bills_with_customer_id, 0)      AS bills_with_customer_id,
  coalesce(b.new_customers, 0)               AS new_customers,
  coalesce(b.new_customers_pos, 0)           AS new_customers_pos,
  coalesce(b.bills_requested, 0)             AS bills_requested,
  coalesce(b.bills_non_requested, 0)         AS bills_non_requested,
  coalesce(b.bills_student, 0)               AS bills_student,
  coalesce(b.bills_platform, 0)              AS bills_platform,
  coalesce(p.promo_uses, 0)                  AS promo_uses,
  coalesce(p.promo_discount_thb, 0)          AS promo_discount_thb,
  coalesce(p.promo_acquisition, 0)           AS promo_acquisition,
  coalesce(p.promo_retention, 0)             AS promo_retention,
  coalesce(p.promo_traffic, 0)               AS promo_traffic,
  coalesce(p.promo_upsell, 0)                AS promo_upsell,
  coalesce(p.promo_other, 0)                 AS promo_other,
  -- status + model filters
  b.bills IS NULL                            AS shop_closed,
  b.bills IS NULL AND (e.is_public_holiday OR e.is_new_year OR e.is_songkran
                       OR e.off_run_length >= 3)                  AS closed_explained,
  b.bills IS NOT NULL                        AS use_for_revenue_model,
  b.bills IS NOT NULL
    AND e.date >= DATE '2023-02-01'                                       -- KI03 warm-up
    AND e.date NOT BETWEEN DATE '2025-10-13' AND DATE '2025-11-02'        -- KI01 POS bug
                                             AS use_for_new_customer_model,
  -- outside factors (all of dim_date_external except lineage)
  e.* EXCLUDE (date, _row_num, _source_file)
FROM stg.dim_date_external e
LEFT JOIN bills_day b USING (date)
LEFT JOIN promo_day p USING (date)
WHERE e.date <= study_end();

-- ── 6.5 monthly_channels ──────────────────────────────────────────────
CREATE OR REPLACE TABLE mart.monthly_channels AS
WITH month_dq AS (
  SELECT CAST(record_key AS DATE) AS month,
    bool_or(rule_id = 'C03') AS dq_partial_month,
    bool_or(rule_id = 'R06') AS dq_channel_sum_mismatch,
    bool_or(rule_id = 'R07') AS dq_money_mismatch,
    bool_or(rule_id = 'R08') AS dq_nr_mismatch
  FROM stg.dq_issues WHERE rule_id IN ('C03','R06','R07','R08') GROUP BY 1
),
spons AS (
  SELECT month,
    count(*)                       AS sponsorships,
    sum(coupon_face_value_thb)     AS sponsor_coupon_value_thb,
    sum(cash_thb)                  AS sponsor_cash_thb,
    sum(total_value_thb)           AS sponsor_total_value_thb
  FROM stg.sponsorships WHERE month IS NOT NULL      -- C04: no month -> excluded
  GROUP BY 1
),
promo_m AS (
  SELECT bill_month AS month,
    count(*)                                               AS promo_uses,
    sum(discount_thb)                                      AS promo_discount_thb,
    count(*) FILTER (WHERE campaign_goal = 'acquisition')  AS promo_acquisition,
    count(*) FILTER (WHERE campaign_goal = 'retention')    AS promo_retention,
    count(*) FILTER (WHERE campaign_goal = 'traffic')      AS promo_traffic,
    count(*) FILTER (WHERE campaign_goal = 'upsell')       AS promo_upsell,
    count(*) FILTER (WHERE is_first_visit_calc)            AS promo_uses_first_visit
  FROM mart.fct_promo_use GROUP BY 1
),
bill_m AS (
  SELECT bill_month AS month,
    count(*) FILTER (WHERE is_first_visit_calc)      AS new_customers_calc,
    count(*) FILTER (WHERE platform = 'cunex')       AS bills_cunex,
    count(*) FILTER (WHERE platform = 'gowabi')      AS bills_gowabi,
    count(*) FILTER (WHERE platform = 'muvmi')       AS bills_muvmi
  FROM mart.fct_bill GROUP BY 1
)
SELECT
  m.month, m.days_open, m.revenue_thb, m.revenue_per_day, m.bills, m.avg_bill_thb,
  m.discount_thb, m.customers, m.new_customers, bm.new_customers_calc,
  m.bills_requested, m.bills_non_requested, m.bills_student,
  -- booking channels (raw counts + shares of booking_total)
  ch.customers_total, ch.customers_requested, ch.customers_non_requested,
  ch.booking_total, ch.booking_line, ch.booking_ig_fb, ch.booking_phone,
  ch.booking_walk_in, ch.booking_via_stylist,
  ch.booking_line        / NULLIF(ch.booking_total, 0) AS share_line,
  ch.booking_ig_fb       / NULLIF(ch.booking_total, 0) AS share_ig_fb,
  ch.booking_phone       / NULLIF(ch.booking_total, 0) AS share_phone,
  ch.booking_walk_in     / NULLIF(ch.booking_total, 0) AS share_walk_in,
  ch.booking_via_stylist / NULLIF(ch.booking_total, 0) AS share_stylist,
  ch.booking_total / NULLIF(ch.customers_total, 0)     AS booking_coverage,
  ch.cash_voucher_thb, ch.gowabi_coupon_thb, ch.total_money_thb, ch.days_recorded,
  -- platforms seen on bills
  bm.bills_cunex, bm.bills_gowabi, bm.bills_muvmi,
  -- ad spend
  a.meta_ads_thb, a.tiktok_ads_thb, a.google_ads_thb, a.other_ads_thb, a.total_ads_thb,
  a.is_estimated AS ads_is_estimated,
  -- sponsorships
  coalesce(s.sponsorships, 0)                 AS sponsorships,
  s.sponsor_coupon_value_thb, s.sponsor_cash_thb, s.sponsor_total_value_thb,
  -- campaign mix
  coalesce(pm.promo_uses, 0)                  AS promo_uses,
  coalesce(pm.promo_discount_thb, 0)          AS promo_discount_thb,
  coalesce(pm.promo_acquisition, 0)           AS promo_acquisition,
  coalesce(pm.promo_retention, 0)             AS promo_retention,
  coalesce(pm.promo_traffic, 0)               AS promo_traffic,
  coalesce(pm.promo_upsell, 0)                AS promo_upsell,
  coalesce(pm.promo_uses_first_visit, 0)      AS promo_uses_first_visit,
  -- quality flags
  ch.month IS NULL                            AS dq_no_channel_data,
  coalesce(d.dq_partial_month, false)         AS dq_partial_month,
  coalesce(d.dq_channel_sum_mismatch, false)  AS dq_channel_sum_mismatch,
  coalesce(d.dq_money_mismatch, false)        AS dq_money_mismatch,
  coalesce(d.dq_nr_mismatch, false)           AS dq_nr_mismatch
FROM stg.monthly_summary m
LEFT JOIN stg.channels ch     USING (month)
LEFT JOIN stg.marketing_ads a USING (month)
LEFT JOIN spons s             USING (month)
LEFT JOIN promo_m pm          USING (month)
LEFT JOIN bill_m bm           USING (month)
LEFT JOIN month_dq d          USING (month)
WHERE m.month <= study_end();

-- ── 6.6 Bright Hub marketing (2026 aggregates; not joinable to bills/customers) ──
CREATE OR REPLACE TABLE mart.mkt_link_performance AS
SELECT link_row_id, link_campaign, link_placement, link_code, short_url, platform_guess, is_paid_ad_link,
       clicks, visitors_cookie, signups, bookings, visits, revenue_90d_thb,
       round(visits / NULLIF(bookings, 0), 3)        AS show_rate,
       round(bookings / NULLIF(clicks, 0), 4)        AS booking_per_click,
       round(revenue_90d_thb / NULLIF(visits, 0), 0) AS revenue_per_visit_thb,
       export_date, period, followup_days
FROM stg.hub_tracked_links;

CREATE OR REPLACE TABLE mart.mkt_booking_channel AS
SELECT channel, channel_th, bookings, bookings_online, visits, cancelled_no_show, new_customers, customers,
       revenue_30d_thb,
       round(visits / NULLIF(bookings, 0), 3)            AS show_rate,
       round(new_customers / NULLIF(customers, 0), 3)    AS new_customer_share,
       round(revenue_30d_thb / NULLIF(customers, 0), 0)  AS revenue_30d_per_customer_thb,
       round(bookings / sum(bookings) OVER (), 3)        AS booking_share,
       export_date, period, followup_days
FROM stg.hub_booking_channels;

CREATE OR REPLACE TABLE mart.mkt_signup_source AS
SELECT heard_from, heard_from_th, members, is_marketing_source,
       round(members / sum(members) FILTER (WHERE is_marketing_source) OVER (), 3) AS share_of_marketing_answers,
       export_date, period
FROM stg.hub_signup_heard_from;

-- Hub's own 30-day follow-up per promotion, with the team's campaign family / goal
CREATE OR REPLACE TABLE mart.mkt_promo_followup AS
SELECT h.kind, h.campaign, m.campaign_clean, m.campaign_family, m.campaign_goal,
       h.uses, h.customers, h.discount_thb, h.bill_total_thb, h.spend_next_30d_thb,
       round(h.spend_next_30d_thb / NULLIF(h.discount_thb, 0), 2) AS spend_30d_per_discount_baht,
       round(h.discount_thb / NULLIF(h.bill_total_thb + h.discount_thb, 0), 3) AS discount_rate,
       m.campaign IS NOT NULL AS in_campaign_map,
       h.export_date, h.period, h.followup_days
FROM stg.hub_promo_results h
LEFT JOIN stg.campaign_map m ON m.campaign = h.campaign;   -- same key as fct_promo_use

-- ── 6.7 Checks: fail the run if marts don't reconcile with stg ────────
SELECT CASE WHEN (SELECT count(*) FROM mart.fct_bill) <> (SELECT count(*) FROM stg.bills)
            THEN error('fct_bill row count <> stg.bills') END;
SELECT CASE WHEN abs((SELECT sum(total_thb) FROM mart.fct_bill) - (SELECT sum(total_thb) FROM stg.bills)) > 1
            THEN error('fct_bill revenue <> stg.bills') END;
SELECT CASE WHEN (SELECT count(DISTINCT bill_id) FROM mart.fct_bill) <> (SELECT count(*) FROM mart.fct_bill)
            THEN error('fct_bill bill_id not unique') END;
SELECT CASE WHEN (SELECT count(*) FROM mart.fct_promo_use) <> (SELECT count(*) FROM stg.promotions)
            THEN error('fct_promo_use row count <> stg.promotions') END;
SELECT CASE WHEN (SELECT count(*) FROM mart.fct_promo_use WHERE campaign_family IS NULL) > 0
            THEN error('fct_promo_use has campaign without family') END;
SELECT CASE WHEN (SELECT count(*) FROM mart.dim_customer) <> (SELECT count(DISTINCT customer_id) FROM mart.dim_customer)
            THEN error('dim_customer customer_id not unique') END;
SELECT CASE WHEN (SELECT count(*) FROM mart.daily_features) <> (SELECT count(DISTINCT date) FROM mart.daily_features)
            THEN error('daily_features date not unique') END;
SELECT CASE WHEN abs((SELECT sum(revenue_thb) FROM mart.daily_features) - (SELECT sum(total_thb) FROM mart.fct_bill)) > 1
            THEN error('daily_features revenue <> fct_bill') END;
SELECT CASE WHEN (SELECT sum(new_customers) FROM mart.daily_features)
              <> (SELECT count(*) FROM mart.dim_customer WHERE first_visit_date IS NOT NULL)
            THEN error('new customers by day <> customers with a first visit') END;
SELECT CASE WHEN (SELECT count(*) FROM mart.monthly_channels) <> (SELECT count(*) FROM stg.monthly_summary)
            THEN error('monthly_channels row count <> stg.monthly_summary') END;

SELECT CASE WHEN (SELECT count(*) FROM mart.mkt_link_performance) <> (SELECT count(*) FROM stg.hub_tracked_links)
            THEN error('mkt_link_performance row count <> stg.hub_tracked_links') END;
SELECT CASE WHEN (SELECT count(*) FROM mart.mkt_booking_channel) <> (SELECT count(*) FROM stg.hub_booking_channels)
            THEN error('mkt_booking_channel row count <> stg.hub_booking_channels') END;
SELECT CASE WHEN (SELECT count(*) FROM mart.mkt_signup_source) <> (SELECT count(*) FROM stg.hub_signup_heard_from)
            THEN error('mkt_signup_source row count <> stg.hub_signup_heard_from') END;
SELECT CASE WHEN (SELECT count(*) FROM mart.mkt_promo_followup) <> (SELECT count(*) FROM stg.hub_promo_results)
            THEN error('mkt_promo_followup row count <> stg.hub_promo_results') END;

COMMIT;
