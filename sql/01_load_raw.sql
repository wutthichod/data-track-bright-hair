-- 01_load_raw.sql
-- Load every CSV as-is into the raw schema. Rebuilt on every run.
-- Rules: explicit types (no guessing), explicit CSV format, no cleaning here.

CREATE SCHEMA IF NOT EXISTS raw;

-- Reusable loader: fixed CSV format + 3 tracking columns.
-- TEMP = exists only for this connection, not saved in bright.duckdb.
CREATE OR REPLACE TEMP MACRO raw_csv(path, cols) AS TABLE
  SELECT * RENAME (filename AS _source_file),
         row_number() OVER () AS _row_num,
         now()               AS _loaded_at
  FROM read_csv(path, header=true, delim=',', quote='"', escape='"',
                filename=true, columns=cols);

-- ── Transaction tables ────────────────────────────────────────────────
CREATE OR REPLACE TABLE raw.bills AS
SELECT * FROM raw_csv('data/raw/bills.csv', {
  'bill_id':'VARCHAR', 'date':'DATE', 'weekday':'VARCHAR', 'hour':'INTEGER',
  'duration_min':'DOUBLE', 'primary_staff':'VARCHAR', 'request_tag':'VARCHAR',
  'customer_id':'VARCHAR', 'is_first_visit':'BOOLEAN', 'total_thb':'DOUBLE',
  'discount_thb':'DOUBLE', 'main_service':'VARCHAR', 'main_category':'VARCHAR',
  'item_count':'INTEGER', 'has_student_item':'BOOLEAN', 'has_foreigner_tag':'BOOLEAN'});

CREATE OR REPLACE TABLE raw.bill_items AS
SELECT * FROM raw_csv('data/raw/bill_items.csv', {
  'bill_id':'VARCHAR', 'date':'DATE', 'staff':'VARCHAR', 'request_tag':'VARCHAR',
  'category':'VARCHAR', 'subcategory':'VARCHAR', 'item':'VARCHAR',
  'qty':'INTEGER', 'revenue_thb':'DOUBLE'});

CREATE OR REPLACE TABLE raw.promotions AS
SELECT * FROM raw_csv('data/raw/promotions.csv', {
  'bill_id':'VARCHAR', 'kind':'VARCHAR', 'action':'VARCHAR', 'campaign':'VARCHAR',
  'member_tier':'VARCHAR', 'discount_thb':'DOUBLE'});

-- ── Reference tables ──────────────────────────────────────────────────
CREATE OR REPLACE TABLE raw.customers AS
SELECT * FROM raw_csv('data/raw/customers.csv', {
  'customer_id':'VARCHAR', 'gender':'VARCHAR', 'age_band':'VARCHAR',
  'member_tier':'VARCHAR', 'in_crm':'BOOLEAN', 'member_since_month':'VARCHAR',
  'pos_bills':'INTEGER', 'pos_visit_days':'INTEGER', 'pos_spend_thb':'DOUBLE',
  'first_visit':'DATE', 'last_visit':'DATE'});

CREATE OR REPLACE TABLE raw.staff AS
SELECT * FROM raw_csv('data/raw/staff.csv', {
  'code':'VARCHAR', 'role':'VARCHAR', 'first_month':'VARCHAR',
  'last_month':'VARCHAR', 'active_last_90d':'BOOLEAN'});

-- ── Pre-aggregated tables ─────────────────────────────────────────────
CREATE OR REPLACE TABLE raw.daily AS
SELECT * FROM raw_csv('data/raw/daily.csv', {
  'date':'DATE', 'weekday':'VARCHAR', 'revenue_thb':'DOUBLE',
  'bills':'INTEGER', 'new_customers':'INTEGER'});

CREATE OR REPLACE TABLE raw.monthly_summary AS
SELECT * FROM raw_csv('data/raw/monthly_summary.csv', {
  'month':'VARCHAR', 'days_open':'INTEGER', 'revenue_thb':'DOUBLE',
  'revenue_per_day':'DOUBLE', 'bills':'INTEGER', 'avg_bill_thb':'DOUBLE',
  'discount_thb':'DOUBLE', 'customers':'INTEGER', 'new_customers':'INTEGER',
  'bills_R':'INTEGER', 'bills_N':'DOUBLE', 'bills_student':'INTEGER'});

-- channels: taken from the Bright Hub export (data/hub/channels.csv, downloaded
-- 2026-12-06), not the case-study CSV. Same columns and values, but the Hub fills
-- the partly recorded months (2023-09, 2023-11, 2024-01, 2026-10), fixes 2026-06
-- Total Money, and adds 2026-11. Column order differs, so map by header name
-- (types=) instead of position (columns=). Case-study file kept for reference.
CREATE OR REPLACE TABLE raw.channels AS
SELECT ym, "Nรวม", "Rรวม", "รวมลูกค้า", "M", "โทร", "หน้าร้าน", "LINE", "IG/FB", "ช่าง",
       "รวมBooking", "คูปองแทนเงินสด", "คูปอง Gowabi", "Total Money", days,
       filename AS _source_file, row_number() OVER () AS _row_num, now() AS _loaded_at
FROM read_csv('data/hub/channels.csv', header=true, delim=',', quote='"', escape='"',
              filename=true, types={
  'ym':'VARCHAR', 'Nรวม':'DOUBLE', 'Rรวม':'DOUBLE', 'รวมลูกค้า':'DOUBLE',
  'M':'DOUBLE', 'โทร':'DOUBLE', 'หน้าร้าน':'DOUBLE', 'LINE':'DOUBLE',
  'IG/FB':'DOUBLE', 'ช่าง':'DOUBLE', 'รวมBooking':'DOUBLE',
  'คูปองแทนเงินสด':'DOUBLE', 'คูปอง Gowabi':'DOUBLE',
  'Total Money':'DOUBLE', 'days':'INTEGER'});

-- ── Marketing tables ──────────────────────────────────────────────────
CREATE OR REPLACE TABLE raw.marketing_ads AS
SELECT * FROM raw_csv('data/raw/marketing_ads.csv', {
  'month':'VARCHAR', 'meta_ads_thb':'DOUBLE', 'tiktok_ads_thb':'DOUBLE',
  'google_ads_thb':'DOUBLE', 'other_ads_thb':'DOUBLE',
  'source (est = estimated)':'VARCHAR'});

CREATE OR REPLACE TABLE raw.sponsorships AS
SELECT * FROM raw_csv('data/raw/sponsorships.csv', {
  'month':'VARCHAR', 'organisation_type':'VARCHAR', 'status':'VARCHAR',
  'stage':'VARCHAR', 'coupon_face_value_thb':'DOUBLE', 'water_packs':'DOUBLE',
  'cash_thb':'DOUBLE', 'total_value_thb':'DOUBLE', 'content_delivered':'BOOLEAN'});

-- ── Bright Hub marketing exports (2026 only, page-level aggregates) ─────
-- data/hub/tracked-links.csv     /th/hub/marketing/links    period ทั้งหมด, follow-up 90 days
-- data/hub/booking-channels.csv  /th/hub/marketing/channels period ปี 2569, follow-up 30 days
-- data/hub/signup-heard-from.csv /th/hub/marketing/channels period ปี 2569
-- data/hub/promo-results.csv     /th/hub/marketing/promos   period ทั้งหมด, follow-up 30 days
-- Exported 2026-12-06. No dates and no customer rows. Mapped by header name (types=).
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

-- ── Documentation ─────────────────────────────────────────────────────
CREATE OR REPLACE TABLE raw.readme AS
SELECT filename AS _source_file, content, now() AS _loaded_at
FROM read_text('data/raw/README.txt');