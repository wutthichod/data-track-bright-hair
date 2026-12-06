-- 07_hub_marketing.sql : marketing aggregates exported from Bright Hub (2026 only).
-- These four files are page-level CSV exports (no dates, no customer rows), so they
-- stay separate from the bill-level marts and are NOT joined to customers.
--   data/hub/tracked-links.csv     /th/hub/marketing/links    "ลิงก์ติดตามทั้งหมด", period ทั้งหมด, follow-up 90 days
--   data/hub/booking-channels.csv  /th/hub/marketing/channels "ทุกช่องทาง",          period ปี 2569, follow-up 30 days
--   data/hub/signup-heard-from.csv /th/hub/marketing/channels "สมาชิกใหม่รู้จักเราจากไหน", period ปี 2569
--   data/hub/promo-results.csv     /th/hub/marketing/promos   "แต่ละโปร / คูปอง",      period ทั้งหมด, follow-up 30 days
-- All exported 2026-12-06 (POS data to 2026-12-05). Hub booking data only exists for 2026.
-- Attribution (Hub): booking -> last tracked link/channel before booking; new customer ->
-- first link; link visitors = cookie-consented only (clicks >> visitors).
-- Columns are mapped by header name (types=), not position.
CREATE SCHEMA IF NOT EXISTS mart;
BEGIN TRANSACTION;

CREATE OR REPLACE TEMP MACRO hub_meta() AS DATE '2026-12-06';

-- ── 7.1 raw: as-is ────────────────────────────────────────────────────
CREATE OR REPLACE TABLE raw.hub_tracked_links AS
SELECT * RENAME (filename AS _source_file), row_number() OVER () AS _row_num, now() AS _loaded_at
FROM read_csv('data/hub/tracked-links.csv', header=true, delim=',', quote='"', escape='"', filename=true, types={
  'แคมเปญ':'VARCHAR', 'ลิงก์':'VARCHAR', 'ลิงก์สั้น':'VARCHAR', 'คลิก':'INTEGER', 'ผู้เข้าชม':'INTEGER',
  'สมัคร':'INTEGER', 'จอง':'INTEGER', 'มาจริง':'INTEGER', 'ยอดขาย 90 วัน':'DOUBLE'});

CREATE OR REPLACE TABLE raw.hub_booking_channels AS
SELECT * RENAME (filename AS _source_file), row_number() OVER () AS _row_num, now() AS _loaded_at
FROM read_csv('data/hub/booking-channels.csv', header=true, delim=',', quote='"', escape='"', filename=true, types={
  'ช่องทาง':'VARCHAR', 'จอง':'INTEGER', 'จองออนไลน์':'INTEGER', 'มาจริง':'INTEGER', 'ยกเลิก/ไม่มา':'INTEGER',
  'ลูกค้าใหม่':'INTEGER', 'ลูกค้า':'INTEGER', 'ยอดขาย 30 วัน':'DOUBLE'});

CREATE OR REPLACE TABLE raw.hub_signup_heard_from AS
SELECT * RENAME (filename AS _source_file), row_number() OVER () AS _row_num, now() AS _loaded_at
FROM read_csv('data/hub/signup-heard-from.csv', header=true, delim=',', quote='"', escape='"', filename=true, types={
  'ช่องทาง':'VARCHAR', 'คน':'INTEGER'});

CREATE OR REPLACE TABLE raw.hub_promo_results AS
SELECT * RENAME (filename AS _source_file), row_number() OVER () AS _row_num, now() AS _loaded_at
FROM read_csv('data/hub/promo-results.csv', header=true, delim=',', quote='"', escape='"', filename=true, types={
  'ประเภท':'VARCHAR', 'โปร / แคมเปญ':'VARCHAR', 'ครั้ง':'INTEGER', 'ลูกค้า':'INTEGER', 'ส่วนลด':'DOUBLE',
  'ยอดบิล':'DOUBLE', 'ใช้จ่ายต่อ 30 วัน':'DOUBLE'});

-- ── 7.2 stg: English names, keys, small derived fields ────────────────
-- Hub channel label -> short key (shared by booking channels and signup answers)
CREATE OR REPLACE TEMP MACRO hub_channel_key(x) AS CASE trim(x)
  WHEN 'LINE OA' THEN 'line_oa'            WHEN 'Walk-in หน้าร้าน' THEN 'walk_in'
  WHEN 'โทร' THEN 'phone'                  WHEN 'Facebook (ไม่จ่าย)' THEN 'facebook_organic'
  WHEN 'Instagram (ไม่จ่าย)' THEN 'instagram_organic' WHEN 'TikTok (ไม่จ่าย)' THEN 'tiktok_organic'
  WHEN 'Google ค้นหา (ไม่จ่าย)' THEN 'google_search_organic' WHEN 'เข้าเว็บตรง' THEN 'web_direct'
  WHEN 'เพื่อนแนะนำ / เว็บอื่น' THEN 'referral_other_web' WHEN 'สปอนเซอร์ / บูธ' THEN 'sponsor_booth'
  WHEN 'อื่น ๆ' THEN 'other'
  ELSE 'unmapped' END;

CREATE OR REPLACE TABLE stg.hub_tracked_links AS
SELECT
  _row_num                                  AS link_row_id,
  trim("แคมเปญ")                            AS link_campaign,       -- marketing post/ad name, NOT a POS promotion
  NULLIF(trim("ลิงก์"), '')                  AS link_placement,
  trim("ลิงก์สั้น")                           AS short_url,
  regexp_extract("ลิงก์สั้น", '/(t|go)/([^/?#]+)', 2) AS link_code,
  CASE WHEN "แคมเปญ" ILIKE '%tiktok%'                      THEN 'tiktok'
       WHEN "แคมเปญ" ILIKE '%meta%' OR "แคมเปญ" ILIKE '%facebook%' OR "แคมเปญ" ILIKE '%fb%'
         OR "แคมเปญ" ILIKE '%wed bc%'                        THEN 'facebook'
       WHEN "แคมเปญ" ILIKE '%ig%' OR "แคมเปญ" ILIKE '%instagram%' THEN 'instagram'
       WHEN "แคมเปญ" ILIKE '%line%'                         THEN 'line'
       WHEN "แคมเปญ" ILIKE '%google%'                       THEN 'google'
       WHEN "แคมเปญ" ILIKE '%chatgpt%'                      THEN 'chatgpt'
       WHEN "แคมเปญ" ILIKE '%sponsor%' OR "แคมเปญ" ILIKE '%cunex%' THEN 'sponsor_partner'
       ELSE 'other' END                     AS platform_guess,      -- from the name only; export has no channel column
  ("แคมเปญ" ILIKE '%ads%' OR "แคมเปญ" ILIKE '%แอด%') AS is_paid_ad_link,
  "คลิก"      AS clicks,
  "ผู้เข้าชม"  AS visitors_cookie,                                    -- cookie-consented visitors only
  "สมัคร"     AS signups,
  "จอง"       AS bookings,                                            -- last-touch link before booking
  "มาจริง"     AS visits,
  "ยอดขาย 90 วัน" AS revenue_90d_thb,
  hub_meta()  AS export_date, 'all' AS period, 90 AS followup_days,
  _row_num, _source_file
FROM raw.hub_tracked_links;

CREATE OR REPLACE TABLE stg.hub_booking_channels AS
SELECT
  hub_channel_key("ช่องทาง") AS channel, trim("ช่องทาง") AS channel_th,
  "จอง" AS bookings, "จองออนไลน์" AS bookings_online, "มาจริง" AS visits,
  "ยกเลิก/ไม่มา" AS cancelled_no_show, "ลูกค้าใหม่" AS new_customers, "ลูกค้า" AS customers,
  "ยอดขาย 30 วัน" AS revenue_30d_thb,
  hub_meta() AS export_date, '2026' AS period, 30 AS followup_days,
  _row_num, _source_file
FROM raw.hub_booking_channels;

CREATE OR REPLACE TABLE stg.hub_signup_heard_from AS
SELECT
  CASE trim("ช่องทาง")
    WHEN 'เดินผ่าน / อยู่ใกล้' THEN 'walk_by_nearby'   WHEN 'เพื่อนแนะนำ' THEN 'friend_referral'
    WHEN 'TikTok' THEN 'tiktok'                       WHEN 'Instagram' THEN 'instagram'
    WHEN 'ค้นหาใน Google' THEN 'google_search'          WHEN 'Facebook' THEN 'facebook'
    WHEN 'สปอนเซอร์ / บูธ / อีเวนต์' THEN 'sponsor_booth_event'
    WHEN 'แอป / คูปองพาร์ทเนอร์' THEN 'partner_app_coupon' WHEN 'Google Maps' THEN 'google_maps'
    WHEN 'อินฟลูเอนเซอร์ / รีวิว' THEN 'influencer_review' WHEN 'ChatGPT / AI' THEN 'ai_assistant'
    WHEN 'อื่นๆ' THEN 'other'
    WHEN 'ลูกค้าเก่าของร้าน' THEN 'existing_customer'   WHEN 'ตามช่างประจำมา' THEN 'followed_stylist'
    ELSE 'unmapped' END                       AS heard_from,
  trim("ช่องทาง")                             AS heard_from_th,
  "คน"                                        AS members,           -- multi-select: sums exceed respondents
  trim("ช่องทาง") NOT IN ('ลูกค้าเก่าของร้าน', 'ตามช่างประจำมา') AS is_marketing_source,
  hub_meta() AS export_date, '2026' AS period,
  _row_num, _source_file
FROM raw.hub_signup_heard_from;

CREATE OR REPLACE TABLE stg.hub_promo_results AS
SELECT
  CASE trim("ประเภท")
    WHEN 'ส่วนลดหน้าร้าน / ระบุเอง' THEN 'store_discount' WHEN 'สิทธิ์สมาชิก' THEN 'member_benefit'
    WHEN 'ส่วนลดแพ็กเกจ' THEN 'package'               WHEN 'คูปอง / รางวัล' THEN 'coupon_reward'
    ELSE 'unmapped' END                         AS kind,              -- same keys as stg.promotions.kind
  trim("ประเภท")                               AS kind_th,
  "โปร / แคมเปญ"                               AS campaign_raw,
  trim("โปร / แคมเปญ")                          AS campaign,
  "ครั้ง" AS uses, "ลูกค้า" AS customers, "ส่วนลด" AS discount_thb, "ยอดบิล" AS bill_total_thb,
  "ใช้จ่ายต่อ 30 วัน" AS spend_next_30d_thb,
  hub_meta() AS export_date, 'all' AS period, 30 AS followup_days,
  _row_num, _source_file
FROM raw.hub_promo_results;

-- ── 7.3 mart ──────────────────────────────────────────────────────────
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
LEFT JOIN (SELECT DISTINCT ON (clean_campaign) * FROM
            (SELECT *, trim(regexp_replace(campaign, '^[\x{0E31}\x{0E34}-\x{0E3A}\x{0E47}-\x{0E4E}]+', '')) AS clean_campaign
             FROM stg.campaign_map)) m
       ON m.clean_campaign = trim(regexp_replace(h.campaign, '^[\x{0E31}\x{0E34}-\x{0E3A}\x{0E47}-\x{0E4E}]+', ''));

-- ── 7.4 Checks ────────────────────────────────────────────────────────
SELECT CASE WHEN (SELECT count(*) FROM stg.hub_booking_channels WHERE channel = 'unmapped') > 0
            THEN error('hub_booking_channels has an unmapped channel label') END;
SELECT CASE WHEN (SELECT count(*) FROM stg.hub_signup_heard_from WHERE heard_from = 'unmapped') > 0
            THEN error('hub_signup_heard_from has an unmapped answer') END;
SELECT CASE WHEN (SELECT count(*) FROM stg.hub_promo_results WHERE kind = 'unmapped') > 0
            THEN error('hub_promo_results has an unmapped promo type') END;
SELECT CASE WHEN (SELECT count(*) FROM mart.mkt_link_performance) <> (SELECT count(*) FROM raw.hub_tracked_links)
            THEN error('mkt_link_performance row count <> raw') END;

COMMIT;
