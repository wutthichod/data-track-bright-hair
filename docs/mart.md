# Mart tables — column guide

| Table | What it is |
|---|---|
| fct_bill | Every bill, with its customer visit number, campaign, platform and data-quality flags |
| fct_promo_use | Every promotion used on a bill, with campaign type and goal |
| dim_customer | Every customer: when they first came, how they came, and whether they came back |
| daily_features | Every day: shop totals plus calendar, holidays, Chula term, events and weather |
| monthly_channels | Every month: shop totals plus booking channels, ad spend, sponsorships and campaign mix |
| mkt_link_performance | Every tracking link (Bright Hub, 2026): clicks, bookings, visits and 90-day revenue |
| mkt_booking_channel | Every booking channel (Bright Hub, 2026): bookings, show rate, new customers, 30-day revenue |
| mkt_signup_source | Every answer to "how did you hear about us" at member signup (Bright Hub, 2026) |
| mkt_promo_followup | Every promotion / coupon (Bright Hub): uses, discount and spend in the next 30 days |

## fct_bill (1 row = 1 bill)

One row for every bill (79,509). This is the main table. Use it for anything about
sales, services, staff or visits. Each bill shows whether it was the customer's first
visit, which campaign was used, and any data problems (`dq_` columns, true = problem).

| Column | Meaning |
|---|---|
| bill_id | Bill ID |
| bill_date | Date of the bill |
| bill_month | First day of the bill's month |
| weekday | Day name |
| hour | Hour the bill was made (0–23) |
| duration_min | Service time in minutes |
| staff_code | Code of the main staff member (NULL = not recorded) |
| staff_type | stylist, assistant_other, or unknown |
| request_tag | R = customer asked for a specific stylist, N = did not, NULL = not recorded |
| customer_id | Customer ID (NULL = customer gave no phone) |
| has_customer_id | true if the bill has a customer_id |
| total_thb | Amount paid (revenue), baht |
| discount_thb | Discount on the bill, baht |
| gross_thb | Price before discount, baht |
| main_service | Main service on the bill |
| main_category | Category of the main service |
| item_count | Number of items on the bill |
| has_student_item | true if the bill has a student-price item |
| has_foreigner_tag | true if the customer is tagged as foreign |
| visit_no | This customer's visit number (1 = first visit) |
| is_first_visit_calc | true if this is the customer's first bill in the data |
| is_first_visit_pos | First-visit flag from the POS (less reliable) |
| days_since_prev_visit | Days since this customer's previous bill |
| n_promos | Number of promotions used on the bill |
| promo_discount_thb | Total discount from promotions, baht |
| has_promo | true if any promotion was used |
| campaign | Main campaign on the bill (largest discount) |
| campaign_clean | Cleaned campaign name |
| campaign_family | Campaign type (e.g. birthday, cash_voucher, seasonal) |
| campaign_goal | acquisition, retention, traffic, upsell, manual, or other |
| platform | Partner platform: cunex, muvmi, gowabi, or NULL |
| dq_first_visit_unreliable | true if the first-visit info can't be trusted (POS bug window or before 2023-02) |
| dq_n_tag_incomplete | true if the R/N tag was not fully recorded (before 2023-08-20) |
| dq_no_items | true if the bill has no items |
| dq_item_count_mismatch | true if item_count doesn't match the item rows |
| dq_hour_outside | true if hour is outside opening hours |
| dq_duration_bad | true if duration is 0 or over 8 hours |
| dq_zero_value | true if the bill total is 0 |
| dq_dedup_fixed | true if duplicate item rows were removed (Jan–Mar 2024) |

## fct_promo_use (1 row = 1 promotion used on a bill)

One row for every promotion use (18,479). A bill can have more than one. Use it to
compare campaigns: how often each is used, how much discount it costs, and how many
uses are on a customer's first visit (does it bring new customers?).

| Column | Meaning |
|---|---|
| promo_use_id | Promotion use ID |
| bill_id | Bill the promotion was used on |
| bill_date | Date of the bill |
| bill_month | First day of the bill's month |
| customer_id | Customer ID (NULL = no phone) |
| kind | member_benefit, store_discount, package, or coupon_reward |
| kind_th | Kind in Thai, as in the POS |
| action | redeem or buy_package |
| campaign | Campaign name |
| campaign_raw | Campaign name before cleaning |
| member_tier | Member tier at the time |
| campaign_clean | Cleaned campaign name |
| campaign_family | Campaign type |
| campaign_goal | acquisition, retention, traffic, upsell, manual, or other |
| discount_thb | Discount from this promotion, baht |
| bill_total_thb | Amount paid on the whole bill, baht |
| staff_type | stylist, assistant_other, or unknown |
| request_tag | R, N, or NULL |
| visit_no | Customer's visit number on this bill |
| is_first_visit_calc | true if used on the customer's first visit |
| is_first_visit_pos | First-visit flag from the POS |
| dq_first_visit_unreliable | true if the first-visit info can't be trusted |
| platform | Partner platform found in the campaign name, or NULL |

## dim_customer (1 row = 1 customer)

One row for every customer with an ID (15,077). Use it for return rate: which first
campaign or platform brings customers who come back. For fair return rates, leave out
`is_warmup` customers and `is_censored_60d` / `is_censored_90d` customers.

| Column | Meaning |
|---|---|
| customer_id | Customer ID |
| gender | Gender |
| age_band | Age group |
| member_tier | Member tier |
| in_crm | true if the customer is in the CRM |
| first_visit_date | Date of first bill |
| last_visit_date | Date of last bill |
| n_visits | Number of bills |
| total_spend_thb | Total paid, baht |
| first_campaign | Campaign used on the first visit (NULL = none) |
| first_campaign_family | Type of that campaign |
| first_campaign_goal | Goal of that campaign |
| first_platform | Partner platform on the first visit, or NULL |
| first_request_tag | R/N on the first visit |
| first_bill_thb | Amount paid on the first visit, baht |
| days_to_second_visit | Days from first to second visit (NULL = never came back) |
| returned_60d | true if came back within 60 days of the first visit |
| returned_90d | true if came back within 90 days of the first visit |
| is_warmup | true if first visit is before 2023-02 (may not really be new) |
| is_censored_60d | true if first visit is after 2026-09-01 (not enough data to see a 60-day return) |
| is_censored_90d | true if first visit is after 2026-08-02 (not enough data to see a 90-day return) |
| dq_first_visit_unreliable | true if the first-visit info can't be trusted |

## daily_features (1 row = 1 day)

One row for every day from 2022-08-01 to 2026-10-31 (1,553), including closed days.
Use it to see how outside factors (rain, exams, holidays, events) change revenue and
customers. Filter with `use_for_revenue_model` or `use_for_new_customer_model`.

| Column | Meaning |
|---|---|
| date | Date |
| bills | Number of bills |
| revenue_thb | Revenue, baht |
| avg_bill_thb | Average bill, baht (NULL if closed) |
| discount_thb | Total discount, baht |
| customers | Number of different customers (with ID) |
| bills_with_customer_id | Bills that have a customer_id |
| new_customers | First-visit customers (calculated) |
| new_customers_pos | First-visit customers (POS flag) |
| bills_requested | Bills tagged R |
| bills_non_requested | Bills tagged N |
| bills_student | Bills with a student-price item |
| bills_platform | Bills linked to a partner platform |
| promo_uses | Promotions used |
| promo_discount_thb | Discount from promotions, baht |
| promo_acquisition | Promotions used with goal acquisition |
| promo_retention | … goal retention |
| promo_traffic | … goal traffic |
| promo_upsell | … goal upsell |
| promo_other | … goal manual or other |
| shop_closed | true if no bills that day |
| closed_explained | true if closed on a holiday or long break |
| use_for_revenue_model | true if the shop was open |
| use_for_new_customer_model | true if open, from 2023-02, and outside the POS bug window (2025-10-13..11-02) |
| month | First day of the month |
| dow | Day of week, 0 = Monday … 6 = Sunday |
| weekday | Day name |
| is_weekend | Saturday or Sunday |
| day_of_month | Day number 1–31 |
| is_payday_window | Day 25 to day 2 of next month |
| holiday_name | Public holiday name, or NULL |
| is_public_holiday | Public holiday (incl. substitute days) |
| is_bridge_holiday | Extra holiday announced by government |
| is_songkran | Songkran day |
| is_new_year | 31 Dec – 2 Jan |
| is_long_weekend | Part of 3+ days off in a row |
| off_run_length | Length of the days-off run this day is in (0 = working day) |
| days_to_next_holiday | Days until the next public holiday |
| academic_year | Chula academic year |
| term | S1, S2, SUMMER, or BREAK |
| term_phase | class, midterm, final, summer, or break |
| term_week | Week number of the term (NULL in break) |
| is_exam | Midterm or final exam period |
| is_pre_term_2w | 14 days before term 1 or 2 starts |
| is_first_2w_of_term | First 14 days of term 1 or 2 |
| is_pre_exam_1w | 7 days before exams start |
| is_post_final_1w | 7 days after finals end |
| days_to_next_final | Days until the next final exam starts |
| is_graduation_ceremony | Chula graduation ceremony day |
| is_graduation_season | 28 days before ceremony through the ceremony |
| is_cutu_football | Chula–Thammasat football match day |
| is_special_closure | Chula closed for flooding (shop open) |
| is_mourning_period | 30-day mourning period (2025-10-24..11-22) |
| is_cny | Chinese New Year |
| is_loy_krathong | Loy Krathong |
| is_valentine | 14 February |
| is_double_date_sale | Date like 1.1, 2.2 … 12.12 (online sale days) |
| days_to_next_graduation | Days until next graduation ceremony |
| temp_max_c | Max temperature, °C |
| temp_min_c | Min temperature, °C |
| temp_mean_c | Mean temperature, °C |
| feels_like_max_c | Max feels-like temperature, °C |
| rain_mm | Rain over the whole day, mm |
| rain_hours | Hours with rain |
| weather_code | Worst weather of the day (WMO code) |
| humidity_mean | Mean humidity, % |
| rain_open_mm | Rain while the shop is open (10:00–20:30), mm — main rain measure |
| rain_open_hours | Hours with rain ≥ 0.5 mm while open |
| rain_peak_13to18_mm | Rain 13:00–18:00 (busiest hours), mm |
| temp_max_open_c | Max temperature while open, °C |
| feels_like_max_open_c | Max feels-like temperature while open, °C |
| ukmo_rain_open_mm | Rain while open, UK Met Office model (cross-check) |
| gfs_rain_open_mm | Rain while open, NOAA GFS model (cross-check, don't use alone) |
| ens_rain_open_mm | Rain while open, average of 3 models |
| ens_rain_mm | Whole-day rain, average of 3 models |
| is_rainy_day | Rain ≥ 1 mm in the day |
| is_heavy_rain | Rain ≥ 20 mm in the day |
| is_rain_during_open | Rain ≥ 5 mm while open |
| is_rain_during_open_ens | Same, using the 3-model average |
| is_hot_day | Feels-like ≥ 40 °C while open |
| rain_mm_3d | Rain over the last 3 days incl. today, mm |
| season | hot (Mar–May), rainy (Jun–Oct), cool (Nov–Feb) |

## monthly_channels (1 row = 1 month)

One row for every month from 2022-08 to 2026-10 (51). Use it for booking channels
(LINE, phone, IG/FB, walk-in), ad spend and sponsorships over time. Booking data starts
2023-07 and got more complete over time, so compare the `share_` columns, not raw counts.

| Column | Meaning |
|---|---|
| month | First day of the month |
| days_open | Days with bills |
| revenue_thb | Revenue, baht |
| revenue_per_day | Revenue per open day, baht |
| bills | Number of bills |
| avg_bill_thb | Average bill, baht |
| discount_thb | Total discount, baht |
| customers | Number of different customers |
| new_customers | New customers (owner's monthly sheet) |
| new_customers_calc | New customers (calculated from bills) |
| bills_requested | Bills tagged R |
| bills_non_requested | Bills tagged N |
| bills_student | Bills with a student-price item |
| customers_total | Customers in the channels sheet |
| customers_requested | Customers tagged R in the channels sheet |
| customers_non_requested | Customers tagged N in the channels sheet |
| booking_total | Bookings recorded |
| booking_line | Bookings via LINE |
| booking_ig_fb | Bookings via Instagram / Facebook |
| booking_phone | Bookings by phone |
| booking_walk_in | Walk-ins |
| booking_via_stylist | Bookings made through a stylist |
| share_line | booking_line ÷ booking_total |
| share_ig_fb | booking_ig_fb ÷ booking_total |
| share_phone | booking_phone ÷ booking_total |
| share_walk_in | booking_walk_in ÷ booking_total |
| share_stylist | booking_via_stylist ÷ booking_total |
| booking_coverage | booking_total ÷ customers_total (how complete the booking record is) |
| cash_voucher_thb | Cash vouchers used, baht |
| gowabi_coupon_thb | Gowabi coupons used, baht |
| total_money_thb | Money total in the channels sheet, baht |
| days_recorded | Days filled in the channels sheet |
| bills_cunex | Bills linked to CUNEX |
| bills_gowabi | Bills linked to Gowabi |
| bills_muvmi | Bills linked to Muvmi |
| meta_ads_thb | Meta (Facebook/Instagram) ad spend, baht |
| tiktok_ads_thb | TikTok ad spend, baht |
| google_ads_thb | Google ad spend, baht |
| other_ads_thb | Other ad spend, baht |
| total_ads_thb | Total ad spend, baht |
| ads_is_estimated | true if ad spend is an estimate |
| sponsorships | Number of sponsorships |
| sponsor_coupon_value_thb | Value of coupons given in sponsorships, baht |
| sponsor_cash_thb | Cash given in sponsorships, baht |
| sponsor_total_value_thb | Total sponsorship value, baht |
| promo_uses | Promotions used |
| promo_discount_thb | Discount from promotions, baht |
| promo_acquisition | Promotions used with goal acquisition |
| promo_retention | … goal retention |
| promo_traffic | … goal traffic |
| promo_upsell | … goal upsell |
| promo_uses_first_visit | Promotions used on a customer's first visit |
| dq_no_channel_data | true if the month has no channels data |
| dq_partial_month | true if the channels sheet doesn't cover every day |
| dq_channel_sum_mismatch | true if booking channels don't add up to booking_total |
| dq_money_mismatch | true if channel money is more than 2% off revenue |
| dq_nr_mismatch | true if R + N ≠ customers_total |

## Bright Hub marketing tables (mkt_*)

Four tables from the shop's Bright Hub marketing pages, exported 2026-12-06 (files in
`data/hub/`). They are built like every other source: raw (`01`) → clean (`02`,
`stg.hub_*`) → data-quality rules M03 / H01 / H02 (`04`) → mart (`06`).

They are **totals for the whole period, not rows per bill or customer**, so they have no
dates and cannot be joined to `fct_bill` or `dim_customer`. Hub booking data only exists
for 2026. Use them to compare links, channels and promotions side by side.

How Hub counts: a booking is credited to the **last** link or channel before booking; a
new customer to the **first** link that brought them; link "visitors" are only people
who accepted cookies (so clicks are much higher than visitors). Revenue is the POS spend
of those customers in the follow-up window. Links use 90 days, channels and promotions
use 30 days, so don't compare revenue across these tables directly.

Source column: **Hub** = number or text exported from the Hub page (only renamed and
cleaned), **calc** = calculated in this pipeline, **seed** = from `seeds/campaign_map.csv`,
**load** = set when loading the file.

## mkt_link_performance (1 row = 1 tracking link)

One row for every tracking link (69) from Hub page *Marketing › Campaigns & links*
(`/th/hub/marketing/links`, period: all, follow-up 90 days). Links with 0 bookings are
often "not measurable" rather than "did not work": paid-ad clicks rarely accept cookies
and ads have no UTM yet (DQ rule H02 lists them).

| Column | Source | Meaning |
|---|---|---|
| link_row_id | calc | Row number in the export (Hub gives no link ID) |
| link_campaign | Hub | Name the marketing team gave the link (a post, ad or placement — not a POS promotion) |
| link_placement | Hub | Extra label, often empty |
| link_code | calc | Short-link code taken from the URL |
| short_url | Hub | Full short link, e.g. brighthairstudio.com/t/… |
| platform_guess | calc | Platform guessed from the link name (line, facebook, instagram, tiktok, google, chatgpt, sponsor_partner, other). The export has no channel column — check with the marketing team |
| is_paid_ad_link | calc | true if the name says "ads" or "แอด" |
| clicks | Hub | Times the link was opened (includes ad and bot clicks) |
| visitors_cookie | Hub | Different visitors who accepted cookies |
| signups | Hub | Member signups after coming from the link |
| bookings | Hub | Bookings credited to this link (last link before booking) |
| visits | Hub | Bookings where the customer came |
| revenue_90d_thb | Hub | POS spend of these customers in 90 days, baht |
| show_rate | calc | visits ÷ bookings |
| booking_per_click | calc | bookings ÷ clicks |
| revenue_per_visit_thb | calc | revenue_90d_thb ÷ visits, baht |
| export_date | load | 2026-12-06 |
| period | load | all |
| followup_days | load | 90 |

## mkt_booking_channel (1 row = 1 booking channel)

One row for every booking channel (11) from Hub page *Marketing › Where customers come
from* (`/th/hub/marketing/channels`, period: 2026, follow-up 30 days).

| Column | Source | Meaning |
|---|---|---|
| channel | calc | line_oa, walk_in, phone, facebook_organic, instagram_organic, tiktok_organic, google_search_organic, web_direct, referral_other_web, sponsor_booth, or other |
| channel_th | Hub | Channel name as shown in Hub |
| bookings | Hub | Bookings (same customer same day = 1, rescheduled not counted twice) |
| bookings_online | Hub | Part of bookings made online |
| visits | Hub | Bookings where the customer came |
| cancelled_no_show | Hub | Bookings cancelled or not attended |
| new_customers | Hub | First booking with no earlier POS bill |
| customers | Hub | Different customers |
| revenue_30d_thb | Hub | POS spend in 30 days after the first 2026 booking, baht |
| show_rate | calc | visits ÷ bookings |
| new_customer_share | calc | new_customers ÷ customers |
| revenue_30d_per_customer_thb | calc | revenue_30d_thb ÷ customers, baht |
| booking_share | calc | bookings ÷ bookings of all channels |
| export_date | load | 2026-12-06 |
| period | load | 2026 |
| followup_days | load | 30 |

## mkt_signup_source (1 row = 1 answer)

One row for every answer (14) to "how did you hear about us" at member signup, from the
same Hub page (period: 2026). Members can tick more than one answer and about 41% of
new members answered, so totals are higher than the number of people.

| Column | Source | Meaning |
|---|---|---|
| heard_from | calc | Answer key, e.g. walk_by_nearby, friend_referral, tiktok, existing_customer |
| heard_from_th | Hub | Answer as shown in Hub |
| members | Hub | People who ticked this answer |
| is_marketing_source | calc | false for "already a customer" and "followed my stylist" |
| share_of_marketing_answers | calc | members ÷ all answers that are marketing sources |
| export_date | load | 2026-12-06 |
| period | load | 2026 |

## mkt_promo_followup (1 row = 1 promotion / coupon)

One row for every promotion or coupon (84) from Hub page *Marketing › Coupon & discount
results* (`/th/hub/marketing/promos`, period: all, follow-up 30 days), joined to
`seeds/campaign_map.csv` with the same campaign key as `fct_promo_use`.

| Column | Source | Meaning |
|---|---|---|
| kind | calc | store_discount, member_benefit, package, or coupon_reward (same as fct_promo_use) |
| campaign | Hub | Promotion name (cleaned) |
| campaign_clean | seed | Cleaned campaign name |
| campaign_family | seed | Campaign type |
| campaign_goal | seed | acquisition, retention, traffic, upsell, manual, or other |
| uses | Hub | Times used |
| customers | Hub | Different customers who used it |
| discount_thb | Hub | Total discount, baht |
| bill_total_thb | Hub | Amount paid on bills that used it (after discount), baht |
| spend_next_30d_thb | Hub | What these customers spent in the 30 days after using it, baht |
| spend_30d_per_discount_baht | calc | spend_next_30d_thb ÷ discount_thb (baht of later spend per 1 baht of discount) |
| discount_rate | calc | discount_thb ÷ (bill_total_thb + discount_thb) |
| in_campaign_map | calc | true if the promotion is in campaign_map |
| export_date | load | 2026-12-06 |
| period | load | all |
| followup_days | load | 30 |
