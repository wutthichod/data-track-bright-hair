# Bright Hub exports vs case-study CSV (export 2026-12-06)

Raw files: `data/hub/` (git-ignored; shared with the team outside git; file names follow the shared `data/` folder). Inventory + checksums: `data/hub_manifest.csv` (`python3 script/hub_manifest.py`).

Note: `data/hub/` POS files are the morning export (data to 2026-11-28). The row counts below come from an afternoon export of the same day (data to 2026-12-05), kept in `data/hub/_snapshot_2026-12-06_pm/`. Conclusions are the same.

## 1. POS exports — same data as the case study, plus 5 extra weeks

| Hub file | Case-study file | Overlap check (≤ 2026-10-31) | What Hub adds |
|---|---|---|---|
| `pos_orders.csv` 81,322 | `bills.csv` 79,509 | **identical**: same 79,509 bills, every day's count and revenue match (฿49,810,196) | 1–Nov → 5-Dec-2026 (+1,813 bills) · real `order_id` · stylist **name** instead of S##/T## · `customer_code` (12-char code, not a phone) |
| `pos_items.csv` 98,416 | `bill_items.csv` 96,157 | identical (96,157 rows, ฿52,632,186) | +5 weeks · staff name |
| `pos_promos.csv` 19,924 | `promotions.csv` 19,282 | identical (19,282 rows, discount ฿2,871,132) | +5 weeks · `date` column (case study needed a join to bills) |
| `pos_monthly_summary.csv` 53 | `monthly_summary.csv` 51 | revenue & new customers identical | 2026-11, 2026-12 (partial) · `new_first_bill_R/N`, `customers_R/N` |
| `pos_customers.csv` 16,314 | `customers.csv` 15,077 | same tiers | **exact age** (case study: band) · **birth month** · `points` · `line` flag · `crm_member` · +1,237 customers |

Missing in Hub vs case study: `is_first_visit`, `weekday`, `has_student_item`, `has_foreigner_tag`, `duration` is called `minutes` (derivable from orders + items).

## 2. Sheet / cost exports

| Hub file | Case-study file | Difference |
|---|---|---|
| `sheet_channels_monthly.csv` 40 months | `channels.csv` 39 | Hub **fills the partial months** the case study had (2023-09, 2023-11, 2024-01 … e.g. 2023-09 N 872 vs 300) + 2026-11. Use Hub version. |
| `mkt_cost_monthly.csv` 34 months | `marketing_ads.csv` 34 | same ad columns + `ฟรีแลนซ์` (฿6,795 total). Still ends 2026-09; estimated before 2025-09. |

## 3. New — not in the case study at all (2026 only, aggregates, no row-level data)

| File | Grain | Key columns | Attribution rule (from Hub) |
|---|---|---|---|
| `hub_tracked_links.csv` | 1 row = 1 tracking link (70) | campaign, placement, short link, clicks, visitors, signups, bookings, visits, 30-day revenue | bookings = last link before booking; new customer = first link; visitors = cookie-consented only |
| `hub_booking_channels.csv` | 1 row = 1 channel (11) | bookings, online, showed up, cancel/no-show, new customers, customers, 30-day revenue | last touch; same customer same day = 1 booking; rescheduled not double-counted |
| `hub_signup_heard_from.csv` | 1 row = 1 answer (14) | “รู้จักร้านจากไหน” at member signup | multi-select; ~41% of new members answered |
| `hub_promo_results.csv` | 1 row = 1 promo/coupon (84), all time | uses, customers, discount, bill value, **spend in next 30 days** | computed by Hub from POS |

## 4. Caveats
- Hub marks the download-page exports as “manager and above”; the analyst account could still download them. Owner/manager should confirm this use.
- `customer_code` ≠ case-study `customer_id`, stylist names ≠ S##/T## codes, `order_id` ≠ `bill_id`. Row order differs slightly (96.5% aligned by position), so a crosswalk needs key matching (date, hour, minutes, total, discount, service, items). On a first matched sample the mapping is consistent 1:1 (code↔name, customer_id↔customer_code); full crosswalk still to build.
- Section 3 files are snapshots of whole-period aggregates — no dates, so no time series. Re-export by month (period filter) to get trends.
