# Mart tables — Bright Hub marketing

Built like every other source: raw in `sql/01_load_raw.sql` → clean in `sql/02_stage.sql` (`stg.hub_*`, `clean_text`) → DQ rules M03 / H01 / H02 in `sql/04_dq.sql` → mart in `sql/06_mart.sql` (section 6.6).

Four small tables from the Bright Hub marketing pages, exported 2026-12-06. They are
**aggregates for 2026 only**: no dates, no customer rows, so they cannot be joined to
`fct_bill` / `dim_customer`. Use them to compare links, channels and promotions side by side.

How Hub counts: a booking is credited to the **last** link/channel before booking; a new
customer to the **first** link that brought them; link "visitors" are only people who accepted
cookies (so clicks are far higher than visitors). Revenue is POS spend of those customers in the
follow-up window after they arrived.

| Table | 1 row = | Period · follow-up | Source page |
|---|---|---|---|
| mkt_link_performance | 1 tracking link (`brighthairstudio.com/t/…`) | all time · 90 days | /th/hub/marketing/links |
| mkt_booking_channel | 1 booking channel | 2026 · 30 days | /th/hub/marketing/channels |
| mkt_signup_source | 1 answer to "รู้จักร้านจากไหน" at member signup | 2026 | /th/hub/marketing/channels |
| mkt_promo_followup | 1 promotion / coupon | all time · 30 days | /th/hub/marketing/promos |

## mkt_link_performance
| Column | Meaning |
|---|---|
| link_campaign | Name the team gave the link (a post, ad or placement — not a POS promotion) |
| link_placement | Extra label (often empty) |
| link_code, short_url | Short-link code and full URL |
| platform_guess | Platform guessed from the name (line, facebook, instagram, tiktok, google, chatgpt, sponsor_partner, other). The export has no channel column |
| is_paid_ad_link | true if the name says ads / แอด |
| clicks | Every time the link was opened (includes ad / bot clicks) |
| visitors_cookie | Unique visitors who accepted cookies |
| signups, bookings, visits | Member signups, bookings (last touch), bookings that showed up |
| revenue_90d_thb | POS spend of these customers in 90 days |
| show_rate, booking_per_click, revenue_per_visit_thb | visits ÷ bookings, bookings ÷ clicks, revenue ÷ visits |

## mkt_booking_channel
| Column | Meaning |
|---|---|
| channel, channel_th | line_oa, walk_in, phone, facebook_organic, instagram_organic, tiktok_organic, google_search_organic, web_direct, referral_other_web, sponsor_booth, other |
| bookings, bookings_online | All bookings (same customer same day = 1) and the online part |
| visits, cancelled_no_show | Showed up / cancelled or no-show |
| new_customers, customers | First booking with no earlier POS bill / distinct customers |
| revenue_30d_thb | POS spend in 30 days after the first booking in 2026 |
| show_rate, new_customer_share, revenue_30d_per_customer_thb, booking_share | derived |

## mkt_signup_source
| Column | Meaning |
|---|---|
| heard_from, heard_from_th | Answer key / Thai label |
| members | People who ticked it (multi-select: totals exceed respondents; ~41% of new members answered) |
| is_marketing_source | false for "already a customer" / "followed my stylist" |
| share_of_marketing_answers | members ÷ all marketing answers |

## mkt_promo_followup
| Column | Meaning |
|---|---|
| kind | store_discount, member_benefit, package, coupon_reward (same keys as fct_promo_use) |
| campaign, campaign_clean, campaign_family, campaign_goal | Joined to seeds/campaign_map |
| uses, customers, discount_thb, bill_total_thb | Times used, distinct customers, discount, bill value |
| spend_next_30d_thb | What those customers spent in the 30 days after using it (Hub's number) |
| spend_30d_per_discount_baht | spend_next_30d ÷ discount (Hub shows 0.9 overall) |
| discount_rate | discount ÷ price before discount |

## Limits
- One snapshot. Re-export each month (period filter) to build a time series.
- Paid-ad links show ~0 bookings: ad clicks rarely pass cookie consent and ads have no UTM yet. "Not measured" ≠ "did not work".
- Row-level bookings / clicks / Pixel events are not exported by Hub; ask the Hub developer.
