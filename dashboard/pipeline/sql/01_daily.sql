-- 01_daily.sql
-- One row per day with bills vs "normal".
-- normal = mean bills of the same weekday within 8 weeks, on usable days (>= 10 bills, shop open).
-- The same is done for new customers (centered only) to see which periods bring new people.
--   normal_trailing : only the 8 weeks BEFORE the day  -> used by the dashboard and alerts (no future data)
--   normal_centered : +-8 weeks around the day          -> EDA method, used for historical event effects
CREATE OR REPLACE TABLE daily AS
WITH d AS (
    SELECT
        date,
        dow,
        month(date)                                        AS mon,
        day_of_month,
        bills,
        revenue_thb,
        new_customers,
        coalesce(shop_closed, false)                       AS shop_closed,
        bills >= 10 AND NOT coalesce(shop_closed, false)   AS usable,
        holiday_name,
        coalesce(is_public_holiday, false) OR coalesce(is_bridge_holiday, false)
          OR coalesce(is_long_weekend, false) OR coalesce(is_new_year, false)
          OR coalesce(is_songkran, false) OR coalesce(is_exam, false)
          OR coalesce(is_pre_exam_1w, false) OR coalesce(is_first_2w_of_term, false)
          OR coalesce(is_graduation_season, false) OR coalesce(is_mourning_period, false)
          OR coalesce(is_special_closure, false)           AS has_event,
        coalesce(is_new_year, false)                       AS is_new_year,
        coalesce(is_songkran, false)                       AS is_songkran,
        coalesce(is_long_weekend, false)                   AS is_long_weekend,
        coalesce(is_exam, false)                           AS is_exam,
        coalesce(is_pre_exam_1w, false)                    AS is_pre_exam_1w,
        coalesce(is_first_2w_of_term, false)               AS is_first_2w_of_term,
        coalesce(is_graduation_ceremony, false)            AS is_graduation_ceremony,
        coalesce(is_mourning_period, false)                AS is_mourning_period,
        rain_open_mm
    FROM src.mart.daily_features
    WHERE date <= getvariable('as_of')
),
n AS (
    SELECT
        a.date,
        avg(b.bills)   FILTER (WHERE b.date < a.date) AS normal_trailing,
        count(b.bills) FILTER (WHERE b.date < a.date) AS n_trailing,
        avg(b.bills)                                  AS normal_centered,
        count(b.bills)                                AS n_centered,
        avg(b.new_customers)                          AS normal_new_centered
    FROM d a
    JOIN d b
      ON b.dow = a.dow
     AND b.usable
     AND b.date <> a.date
     AND b.date BETWEEN a.date - 56 AND a.date + 56
    GROUP BY a.date
)
SELECT
    d.*,
    n.normal_trailing,
    n.n_trailing,
    n.normal_centered,
    n.n_centered,
    CASE WHEN n.n_trailing >= 4 THEN d.bills / n.normal_trailing - 1 END AS pct_trailing,
    CASE WHEN n.n_centered >= 8 THEN d.bills / n.normal_centered - 1 END AS pct_centered,
    n.normal_new_centered,
    CASE WHEN n.n_centered >= 8 AND n.normal_new_centered > 0
         THEN d.new_customers / n.normal_new_centered - 1 END           AS pct_new_centered
FROM d
LEFT JOIN n USING (date)
ORDER BY date;
