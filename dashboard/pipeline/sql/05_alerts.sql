-- 05_alerts.sql
-- Thresholds, alerts and card status. Change the numbers in `thresholds` to tune alerts.

CREATE OR REPLACE TEMP MACRO th_mon(d) AS
    (['ม.ค.','ก.พ.','มี.ค.','เม.ย.','พ.ค.','มิ.ย.','ก.ค.','ส.ค.','ก.ย.','ต.ค.','พ.ย.','ธ.ค.'][month(d)]);
CREATE OR REPLACE TEMP MACRO th_month(d) AS (th_mon(d) || ' ' || (year(d) + 543)::VARCHAR);
CREATE OR REPLACE TEMP MACRO th_date(d)  AS (day(d)::VARCHAR || ' ' || th_mon(d));
CREATE OR REPLACE TEMP MACRO th_gender(g) AS (CASE g WHEN 'F' THEN 'ผู้หญิง' ELSE 'ผู้ชาย' END);
CREATE OR REPLACE TEMP MACRO signed_pct(x) AS
    ((CASE WHEN x >= 0 THEN '+' ELSE '−' END) || printf('%.0f', abs(x) * 100) || '%');

CREATE OR REPLACE TABLE thresholds AS
SELECT * FROM (VALUES
    ('retention_z',      2.0,  'อัตรากลับมาภายใน 90 วัน ต่ำกว่าค่าเฉลี่ย 12 cohort ก่อนหน้า เกินกี่ sd'),
    ('retention_min_n',  50.0, 'cohort ต้องมีลูกค้าอย่างน้อยกี่คนจึงจะเตือน'),
    ('new_customers_z',  2.0,  'ลูกค้าใหม่เทียบปีก่อน ต่ำกว่าค่าเฉลี่ย 12 เดือนก่อนหน้า เกินกี่ sd'),
    ('event_lead_days',  21.0, 'เตือนล่วงหน้ากี่วันก่อนช่วงที่ยอดเคยเปลี่ยน'),
    ('event_min_effect', 0.10, 'ผลในอดีตต้องเกินกี่ % จากปกติ'),
    ('event_min_share',  0.50, 'ต้องเปลี่ยนทิศเดียวกัน (เกิน ±5%) อย่างน้อยกี่ส่วนของครั้งที่ผ่านมา'),
    ('event_max_opposite', 0.10, 'เปลี่ยนสวนทิศได้ไม่เกินกี่ส่วนของครั้งที่ผ่านมา')
) AS t(name, value, description)
UNION ALL
SELECT 'day_anomaly_pct',
       2 * stddev_samp(pct_trailing),
       'วันที่บิลต่างจากปกติเกินกี่ % (= 2 sd ของวันธรรมดาใน 365 วันล่าสุด)'
FROM daily
WHERE usable AND NOT has_event AND pct_trailing IS NOT NULL
  AND date > getvariable('as_of') - 365;

CREATE OR REPLACE TEMP MACRO thr(n) AS ((SELECT value FROM thresholds WHERE name = n));

CREATE OR REPLACE TABLE alerts AS
SELECT * FROM (
    -- 1. second-visit rate of the latest mature cohort is unusually low
    SELECT 'retention_low' AS rule, 'action' AS severity, cohort AS ref_date,
           'ลูกค้า' || th_gender(gender) || 'กลับมาครั้งที่ 2 น้อยกว่าปกติ' AS title,
           printf('กลุ่มที่มาครั้งแรก %s กลับมาภายใน 90 วัน %.0f%% ต่ำกว่าค่าเฉลี่ย 12 เดือนก่อน (%.0f%%)',
                  th_month(cohort), rate90 * 100, mean12 * 100) AS detail
    FROM kpi_second_visit
    WHERE n >= thr('retention_min_n') AND rate90 < mean12 - thr('retention_z') * sd12

    UNION ALL
    -- 2. new customers unusually low vs last year
    SELECT 'new_customers_low', 'action', month,
           'ลูกค้าใหม่น้อยกว่าปกติ',
           printf('%s ได้ลูกค้าใหม่ %d คน %s จากปีก่อน ต่ำกว่าช่วงที่เคยเป็น',
                  th_month(month), new_customers, signed_pct(yoy))
    FROM kpi_new_customers
    WHERE yoy < mean_yoy12 - thr('new_customers_z') * sd_yoy12

    UNION ALL
    -- 3. a period that usually moves bills is coming
    SELECT 'event_ahead', 'action', start_date,
           printf('%s อีก %d วัน', label_th, datediff('day', getvariable('as_of'), start_date)),
           printf('ช่วงนี้ในอดีตบิล%s %s จากปกติ (%d จาก %d ครั้ง) %s',
                  CASE WHEN effect > 0 THEN 'สูงขึ้น' ELSE 'ลดลง' END,
                  signed_pct(effect),
                  CASE WHEN effect > 0 THEN n_up ELSE n_down END, n_episodes,
                  CASE WHEN effect > 0 THEN 'ควรเตรียมคิวและโปรโมตล่วงหน้า'
                       ELSE 'ควรส่งโปรลูกค้าเก่าก่อนถึงช่วงนี้' END)
    FROM calendar_upcoming
    WHERE datediff('day', getvariable('as_of'), start_date) <= thr('event_lead_days')
      AND abs(effect) >= thr('event_min_effect')
      AND (CASE WHEN effect > 0 THEN n_up ELSE n_down END) >= n_episodes * thr('event_min_share')
      AND (CASE WHEN effect > 0 THEN n_down ELSE n_up END) <= n_episodes * thr('event_max_opposite')

    UNION ALL
    -- 4. an ordinary day in the last week far from normal
    SELECT 'day_anomaly', 'info', date,
           printf('%s บิล%sกว่าปกติ %.0f%%', th_date(date),
                  CASE WHEN pct_trailing > 0 THEN 'สูง' ELSE 'ต่ำ' END, abs(pct_trailing) * 100),
           printf('%d บิล จากปกติ %.0f บิล เกินช่วงขึ้นลงปกติ (±%.0f%%)',
                  bills, normal_trailing, thr('day_anomaly_pct') * 100)
    FROM daily
    WHERE date > getvariable('as_of') - 7
      AND usable AND NOT has_event
      AND abs(pct_trailing) > thr('day_anomaly_pct')

    UNION ALL
    -- 5. one-visit customers inside their follow-up window
    SELECT 'followup_due', 'info', getvariable('as_of'),
           printf('ลูกค้าใหม่ %d คนถึงเวลาส่งโปรตาม', sum(n_due)::INTEGER),
           string_agg(printf('%s %d คน มาครั้งแรก %s–%s',
                             th_gender(gender), n_due, th_date(first_visit_from), th_date(first_visit_to)), ', ' ORDER BY gender DESC)
           || ' แล้วยังไม่กลับมา' 
    FROM followup_due
    HAVING sum(n_due) > 0
)
ORDER BY CASE severity WHEN 'action' THEN 0 ELSE 1 END, ref_date;

-- Status shown on the KPI cards.
CREATE OR REPLACE TABLE kpi_status AS
SELECT 'second_visit' AS kpi,
       CASE WHEN EXISTS (SELECT 1 FROM alerts WHERE rule = 'retention_low') THEN 'action' ELSE 'normal' END AS status
UNION ALL
SELECT 'new_customers',
       CASE WHEN EXISTS (SELECT 1 FROM alerts WHERE rule = 'new_customers_low') THEN 'action' ELSE 'normal' END
UNION ALL
SELECT 'bills_7d',
       CASE WHEN EXISTS (SELECT 1 FROM alerts WHERE rule = 'day_anomaly') THEN 'watch' ELSE 'normal' END
UNION ALL
SELECT 'followup',
       CASE WHEN (SELECT sum(n_due) FROM followup_due) > 0 THEN 'action' ELSE 'normal' END;
