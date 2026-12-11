-- 04_calendar.sql
-- Calendar events, their historical effect on bills, and the next 8 weeks.

CREATE OR REPLACE TABLE event_days AS
WITH d AS (
    SELECT *, lead(is_graduation_ceremony) OVER (ORDER BY date) AS next_is_grad FROM daily
)
SELECT date, 'graduation_eve' AS event FROM d WHERE coalesce(next_is_grad, false) AND NOT is_graduation_ceremony
UNION ALL SELECT date, 'graduation'     FROM d WHERE is_graduation_ceremony
UNION ALL SELECT date, 'pre_exam_week'  FROM d WHERE is_pre_exam_1w
UNION ALL SELECT date, 'exam'           FROM d WHERE is_exam
UNION ALL SELECT date, 'new_year'       FROM d WHERE is_new_year
UNION ALL SELECT date, 'songkran'       FROM d WHERE is_songkran
UNION ALL SELECT date, 'early_december' FROM d WHERE mon = 12 AND day_of_month <= 7
UNION ALL SELECT date, 'term_start'     FROM d WHERE is_first_2w_of_term
UNION ALL SELECT date, 'long_weekend'   FROM d WHERE is_long_weekend;

CREATE OR REPLACE TABLE event_labels AS
SELECT * FROM (VALUES
    ('graduation_eve', 'วันก่อนรับปริญญา'),
    ('graduation',     'วันรับปริญญา'),
    ('pre_exam_week',  'สัปดาห์ก่อนสอบ'),
    ('exam',           'ช่วงสอบ'),
    ('new_year',       'ช่วงปีใหม่'),
    ('songkran',       'สงกรานต์'),
    ('early_december', 'ต้นเดือนธันวาคม'),
    ('term_start',     '2 สัปดาห์แรกของเทอม'),
    ('long_weekend',   'วันหยุดยาว')
) AS t(event, label_th);

-- Episodes = runs of event days with gaps of <= 3 days. Effect = mean % vs centered normal.
CREATE OR REPLACE TABLE event_episodes AS
WITH e AS (
    SELECT event, date,
           CASE WHEN datediff('day', lag(date) OVER w, date) <= 3 THEN 0 ELSE 1 END AS new_ep
    FROM event_days
    WINDOW w AS (PARTITION BY event ORDER BY date)
),
g AS (
    SELECT event, date, sum(new_ep) OVER (PARTITION BY event ORDER BY date) AS ep FROM e
)
SELECT g.event, g.ep,
       min(g.date) AS start_date,
       max(g.date) AS end_date,
       avg(d.pct_centered)     FILTER (WHERE d.usable) AS effect,
       avg(d.pct_new_centered) FILTER (WHERE d.usable) AS effect_new,
       count(d.pct_centered)   FILTER (WHERE d.usable) AS n_days
FROM g JOIN daily d USING (date)
GROUP BY g.event, g.ep;

CREATE OR REPLACE TABLE event_effects AS
SELECT
    e.event,
    l.label_th,
    count(*)                                    AS n_episodes,
    avg(e.effect)                               AS effect,
    avg(e.effect_new)                           AS effect_new,
    count(*) FILTER (WHERE e.effect >  0.05)    AS n_up,
    count(*) FILTER (WHERE e.effect < -0.05)    AS n_down
FROM event_episodes e
JOIN event_labels l USING (event)
WHERE e.start_date >= DATE '2023-01-01'
  AND e.n_days > 0
GROUP BY e.event, l.label_th
ORDER BY effect DESC;

-- Next 12 weeks (the overview shows the first 8). There is no calendar for the coming year yet, so event dates are
-- projected from the same dates one year earlier (flag projected_from_last_year).
CREATE OR REPLACE TABLE calendar_upcoming AS
WITH proj AS (
    SELECT event, (date + INTERVAL 1 YEAR)::DATE AS date
    FROM event_days
    WHERE (date + INTERVAL 1 YEAR)::DATE
          BETWEEN getvariable('as_of') + 1 AND getvariable('as_of') + 84
),
e AS (
    SELECT event, date,
           CASE WHEN datediff('day', lag(date) OVER w, date) <= 3 THEN 0 ELSE 1 END AS new_ep
    FROM proj
    WINDOW w AS (PARTITION BY event ORDER BY date)
),
g AS (
    SELECT event, date, sum(new_ep) OVER (PARTITION BY event ORDER BY date) AS ep FROM e
)
SELECT
    g.event,
    f.label_th,
    min(g.date)  AS start_date,
    max(g.date)  AS end_date,
    f.effect,
    f.effect_new,
    f.n_episodes,
    f.n_up,
    f.n_down,
    true         AS projected_from_last_year
FROM g
JOIN event_effects f USING (event)
GROUP BY g.event, g.ep, f.label_th, f.effect, f.effect_new, f.n_episodes, f.n_up, f.n_down
ORDER BY start_date, event;
