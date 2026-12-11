-- 03_customers.sql
-- New customers and second visits. Aggregates only: no customer_id leaves this file.

-- Cohort = month of first visit. A cohort is "mature" for N days once its last
-- customer has had N days to come back.
CREATE OR REPLACE TABLE cohort_second_visit AS
WITH c AS (
    SELECT gender,
           date_trunc('month', first_visit_date)::DATE AS cohort,
           days_to_second_visit
    FROM src.mart.dim_customer
    WHERE NOT is_warmup
      AND NOT coalesce(dq_first_visit_unreliable, false)
      AND gender IN ('M', 'F')
      AND first_visit_date <= getvariable('as_of')
)
SELECT
    cohort,
    gender,
    count(*)                                                AS n,
    count(*) FILTER (WHERE days_to_second_visit <= 90)      AS ret90,
    count(*) FILTER (WHERE days_to_second_visit <= 365)     AS ret365,
    last_day(cohort) + 90  <= getvariable('as_of')          AS mature90,
    last_day(cohort) + 365 <= getvariable('as_of')          AS mature365
FROM c
GROUP BY cohort, gender
ORDER BY cohort, gender;

-- Latest mature cohort per gender, with last year's same month and the 12 cohorts before it.
CREATE OR REPLACE TABLE kpi_second_visit AS
WITH m AS (
    SELECT *, ret90 / n AS rate90 FROM cohort_second_visit WHERE mature90
),
latest AS (SELECT max(cohort) AS cohort FROM m),
prev AS (
    SELECT m.gender,
           avg(m.rate90)          AS mean12,
           stddev_samp(m.rate90)  AS sd12,
           min(m.rate90)          AS min12
    FROM m, latest
    WHERE m.cohort < latest.cohort
      AND m.cohort >= (latest.cohort - INTERVAL 12 MONTH)::DATE
    GROUP BY m.gender
)
SELECT
    m.gender, m.cohort, m.n, m.ret90, m.rate90,
    ly.cohort AS cohort_ly, ly.n AS n_ly, ly.rate90 AS rate90_ly,
    prev.mean12, prev.sd12, prev.min12
FROM m
JOIN latest USING (cohort)
JOIN prev USING (gender)
LEFT JOIN m AS ly
       ON ly.gender = m.gender
      AND ly.cohort = (m.cohort - INTERVAL 1 YEAR)::DATE;

CREATE OR REPLACE TABLE series_second_visit AS
SELECT cohort, gender, n, ret90 / n AS rate90
FROM cohort_second_visit
WHERE mature90
  AND cohort > (SELECT max(cohort) FROM cohort_second_visit WHERE mature90) - INTERVAL 12 MONTH
ORDER BY gender, cohort;

-- Share who make visit k+1 among those who made visit k.
-- Population: first visit at least 1 year before as_of (1-year follow-up), as in the slide figure.
CREATE OR REPLACE TABLE visit_steps AS
WITH c AS (
    SELECT gender, n_visits
    FROM src.mart.dim_customer
    WHERE NOT is_warmup
      AND gender IN ('M', 'F')
      AND first_visit_date <= getvariable('as_of') - 365
),
s AS (SELECT unnest(range(1, 9)) AS k)
SELECT
    c.gender,
    s.k + 1                                                  AS to_visit,
    count(*) FILTER (WHERE c.n_visits >= s.k)                AS base,
    count(*) FILTER (WHERE c.n_visits >= s.k + 1)            AS made_next,
    count(*) FILTER (WHERE c.n_visits >= s.k + 1)
      / count(*) FILTER (WHERE c.n_visits >= s.k)            AS rate
FROM c CROSS JOIN s
GROUP BY c.gender, s.k
ORDER BY c.gender, s.k;

-- When do returners come back? p50-p75 of days to the second visit = follow-up window.
CREATE OR REPLACE TABLE return_window AS
SELECT gender,
       quantile_cont(days_to_second_visit, 0.50) AS p50,
       quantile_cont(days_to_second_visit, 0.75) AS p75,
       count(*)                                  AS n_returners
FROM src.mart.dim_customer
WHERE NOT is_warmup
  AND gender IN ('M', 'F')
  AND days_to_second_visit IS NOT NULL
GROUP BY gender;

-- How many one-visit customers are inside their follow-up window today (count only).
CREATE OR REPLACE TABLE followup_due AS
SELECT
    w.gender,
    round(w.p50)::INTEGER  AS win_start,
    round(w.p75)::INTEGER  AS win_end,
    getvariable('as_of') - round(w.p75)::INTEGER AS first_visit_from,  -- first visit between these dates
    getvariable('as_of') - round(w.p50)::INTEGER AS first_visit_to,
    count(c.gender)        AS n_due
FROM return_window w
LEFT JOIN src.mart.dim_customer c
       ON c.gender = w.gender
      AND c.n_visits = 1
      AND NOT c.is_warmup
      AND datediff('day', c.first_visit_date, getvariable('as_of'))
          BETWEEN round(w.p50) AND round(w.p75)
GROUP BY w.gender, w.p50, w.p75;

-- New customers per complete month vs same month last year.
CREATE OR REPLACE TABLE kpi_new_customers AS
WITH m AS (
    SELECT month, new_customers FROM series_monthly WHERE complete
),
y AS (
    SELECT a.month, a.new_customers, b.new_customers AS new_customers_ly,
           a.new_customers / b.new_customers - 1 AS yoy
    FROM m a JOIN m b ON b.month = (a.month - INTERVAL 1 YEAR)::DATE
),
latest AS (SELECT max(month) AS month FROM y),
hist AS (
    SELECT avg(y.yoy) AS mean_yoy12, stddev_samp(y.yoy) AS sd_yoy12
    FROM y, latest
    WHERE y.month < latest.month
      AND y.month >= (latest.month - INTERVAL 12 MONTH)::DATE
)
SELECT y.*, hist.mean_yoy12, hist.sd_yoy12
FROM y JOIN latest USING (month), hist;
