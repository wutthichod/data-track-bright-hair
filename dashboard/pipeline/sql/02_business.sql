-- 02_business.sql
-- Business health: revenue, bills, average ticket.

CREATE OR REPLACE TABLE series_monthly AS
SELECT
    date_trunc('month', date)::DATE                           AS month,
    sum(revenue_thb)                                          AS revenue,
    sum(bills)::BIGINT                                        AS bills,
    sum(revenue_thb) / nullif(sum(bills), 0)                  AS avg_ticket,
    sum(new_customers)::BIGINT                                AS new_customers,
    last_day(date_trunc('month', date)::DATE) <= getvariable('as_of') AS complete
FROM daily
GROUP BY 1
ORDER BY 1;

-- One row: month-to-date revenue vs same days last year, avg ticket vs previous month,
-- bills in the last 7 days vs trailing normal.
CREATE OR REPLACE TABLE kpi_business AS
WITH p AS (
    SELECT getvariable('as_of') AS d,
           date_trunc('month', getvariable('as_of'))::DATE AS m0
),
cur AS (
    SELECT sum(revenue_thb) AS rev, sum(bills) AS bills
    FROM daily, p WHERE date BETWEEN p.m0 AND p.d
),
ly AS (
    SELECT sum(revenue_thb) AS rev
    FROM daily, p
    WHERE date BETWEEN (p.m0 - INTERVAL 1 YEAR)::DATE AND (p.d - INTERVAL 1 YEAR)::DATE
),
prevm AS (
    SELECT s.month, s.avg_ticket
    FROM series_monthly s, p WHERE s.month = (p.m0 - INTERVAL 1 MONTH)::DATE
),
w AS (
    SELECT sum(bills) AS bills, sum(normal_trailing) AS normal
    FROM daily, p WHERE date > p.d - 7
)
SELECT
    p.d                                   AS as_of,
    p.m0                                  AS month_start,
    cur.rev                               AS revenue_mtd,
    ly.rev                                AS revenue_mtd_ly,
    cur.rev / nullif(ly.rev, 0) - 1       AS revenue_yoy,
    cur.rev / nullif(cur.bills, 0)        AS avg_ticket_mtd,
    prevm.month                           AS prev_month,
    prevm.avg_ticket                      AS avg_ticket_prev_month,
    cur.rev / nullif(cur.bills, 0) / prevm.avg_ticket - 1 AS avg_ticket_change,
    w.bills::BIGINT                       AS bills_7d,
    w.normal                              AS bills_7d_normal,
    w.bills / nullif(w.normal, 0) - 1     AS bills_7d_vs_normal
FROM p, cur, ly, prevm, w;

CREATE OR REPLACE TABLE series_daily_14d AS
SELECT date, bills, normal_trailing
FROM daily
WHERE date > getvariable('as_of') - 14
ORDER BY date;
