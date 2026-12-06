-- 05_external.sql : outside factors per calendar day (holidays, Chula calendar,
-- campus events, weather). One row per date, 2022-08-01 .. 2026-10-31.
-- Source: data/external/dim_date_external.csv (+ dim_date_external_datadict.csv for meanings).
-- Also adds X* data-quality rules to stg.dq_rules / stg.dq_issues and rebuilds
-- stg.dq_summary, so 04_dq.sql must have run first (run.py runs files in order).
BEGIN TRANSACTION;

-- ── 5.1 raw: as-is, explicit types ────────────────────────────────────
CREATE OR REPLACE TABLE raw.dim_date_external AS
SELECT * RENAME (filename AS _source_file),
       row_number() OVER () AS _row_num,
       now()               AS _loaded_at
FROM read_csv('data/external/dim_date_external.csv', header=true, delim=',', quote='"', escape='"',
              filename=true, columns={
  -- calendar
  'date':'DATE', 'ym':'VARCHAR', 'dow':'INTEGER', 'weekday':'VARCHAR',
  'is_weekend':'BOOLEAN', 'day_of_month':'INTEGER', 'is_payday_window':'BOOLEAN',
  -- holiday
  'holiday_name':'VARCHAR', 'is_public_holiday':'BOOLEAN', 'is_bridge_holiday':'BOOLEAN',
  'is_songkran':'BOOLEAN', 'is_new_year':'BOOLEAN', 'is_long_weekend':'BOOLEAN',
  'off_run_length':'INTEGER', 'days_to_next_holiday':'INTEGER',
  -- chula calendar
  'academic_year':'INTEGER', 'term':'VARCHAR', 'term_phase':'VARCHAR', 'term_week':'DOUBLE',
  'is_exam':'BOOLEAN', 'is_pre_term_2w':'BOOLEAN', 'is_first_2w_of_term':'BOOLEAN',
  'is_pre_exam_1w':'BOOLEAN', 'is_post_final_1w':'BOOLEAN', 'days_to_next_final':'INTEGER',
  -- events
  'is_graduation_ceremony':'BOOLEAN', 'is_graduation_season':'BOOLEAN',
  'is_cutu_football':'BOOLEAN', 'is_special_closure':'BOOLEAN', 'is_mourning_period':'BOOLEAN',
  'is_cny':'BOOLEAN', 'is_loy_krathong':'BOOLEAN', 'is_valentine':'BOOLEAN',
  'is_double_date_sale':'BOOLEAN', 'days_to_next_graduation':'DOUBLE',
  -- weather (whole day)
  'temp_max_c':'DOUBLE', 'temp_min_c':'DOUBLE', 'temp_mean_c':'DOUBLE',
  'feels_like_max_c':'DOUBLE', 'rain_mm':'DOUBLE', 'rain_hours':'INTEGER',
  'weather_code':'INTEGER', 'humidity_mean':'INTEGER',
  -- weather (shop open 10:00-20:30)
  'rain_open_mm':'DOUBLE', 'rain_open_hours':'DOUBLE', 'rain_peak_13to18_mm':'DOUBLE',
  'temp_max_open_c':'DOUBLE', 'feels_like_max_open_c':'DOUBLE',
  -- other weather models (cross-check)
  'ukmo_rain_open_mm':'DOUBLE', 'gfs_rain_open_mm':'DOUBLE',
  'ens_rain_open_mm':'DOUBLE', 'ens_rain_mm':'DOUBLE',
  -- weather flags
  'is_rainy_day':'BOOLEAN', 'is_heavy_rain':'BOOLEAN', 'is_rain_during_open':'BOOLEAN',
  'is_rain_during_open_ens':'BOOLEAN', 'is_hot_day':'BOOLEAN', 'rain_mm_3d':'DOUBLE',
  'season':'VARCHAR'});

-- ── 5.2 stg: typed, tidy names, nothing recomputed ────────────────────
-- Only changes: ym -> month (DATE, first of month, joins to monthly tables),
-- whole-number DOUBLEs -> INTEGER, text trimmed, rain_mm_3d rounded (float noise).
CREATE OR REPLACE TABLE stg.dim_date_external AS
SELECT
  date,
  CAST(trim(ym) || '-01' AS DATE)              AS month,
  dow, trim(weekday) AS weekday, is_weekend, day_of_month, is_payday_window,
  NULLIF(trim(holiday_name), '')               AS holiday_name,
  is_public_holiday, is_bridge_holiday, is_songkran, is_new_year, is_long_weekend,
  off_run_length, days_to_next_holiday,
  academic_year, trim(term) AS term, trim(term_phase) AS term_phase,
  CAST(term_week AS INTEGER)                   AS term_week,          -- NULL in BREAK
  is_exam, is_pre_term_2w, is_first_2w_of_term, is_pre_exam_1w, is_post_final_1w,
  days_to_next_final,
  is_graduation_ceremony, is_graduation_season, is_cutu_football, is_special_closure,
  is_mourning_period, is_cny, is_loy_krathong, is_valentine, is_double_date_sale,
  CAST(days_to_next_graduation AS INTEGER)     AS days_to_next_graduation, -- NULL after 2026-10-02
  temp_max_c, temp_min_c, temp_mean_c, feels_like_max_c, rain_mm, rain_hours,
  weather_code, humidity_mean,
  rain_open_mm, rain_open_hours, rain_peak_13to18_mm, temp_max_open_c, feels_like_max_open_c,
  ukmo_rain_open_mm, gfs_rain_open_mm,                                -- gfs NULL 2022-11-30..12-14
  ens_rain_open_mm, ens_rain_mm,
  is_rainy_day, is_heavy_rain, is_rain_during_open, is_rain_during_open_ens, is_hot_day,
  round(rain_mm_3d, 1)                         AS rain_mm_3d,
  trim(season)                                 AS season,
  _row_num, _source_file
FROM raw.dim_date_external;

-- ── 5.3 DQ rules for external data (X*) ───────────────────────────────
-- Delete first so running this file twice doesn't duplicate rows.
DELETE FROM stg.dq_rules  WHERE rule_id LIKE 'X%';
DELETE FROM stg.dq_issues WHERE rule_id LIKE 'X%';

INSERT INTO stg.dq_rules VALUES
  ('X01','dim_date_external','date is unique',                                        'error','exclude'),
  ('X02','dim_date_external','every day from first to last bill date has a row',      'error','exclude'),
  ('X03','dim_date_external','calendar columns agree with date (month, dow, weekend)','error','exclude'),
  ('X04','dim_date_external','value outside expected range (temp, rain, humidity)',   'warn', 'flag'),
  ('X05','dim_date_external','required column is NULL',                               'error','exclude'),
  ('X06','dim_date_external','gfs_rain_open_mm missing (source gap) - use ECMWF/ens', 'info', 'flag'),
  ('X07','bills',            'no-bill day (C01) not explained by holiday/long break', 'info', 'flag');

INSERT INTO stg.dq_issues
SELECT 'X01', date::VARCHAR, count(*)::VARCHAR, '1'
  FROM stg.dim_date_external GROUP BY date HAVING count(*) > 1
UNION ALL
SELECT 'X02', d::DATE::VARCHAR, 'missing', 'row exists'
  FROM range((SELECT min(bill_date) FROM stg.bills),
             (SELECT max(bill_date) FROM stg.bills) + INTERVAL 1 DAY, INTERVAL 1 DAY) t(d)
  WHERE d::DATE NOT IN (SELECT date FROM stg.dim_date_external)
UNION ALL
SELECT 'X03', date::VARCHAR,
       month::VARCHAR || ' / dow ' || dow || ' / weekend ' || is_weekend,
       'month, dow 0=Mon, weekend = dow>=5'
  FROM stg.dim_date_external
  WHERE month <> date_trunc('month', date)
     OR dow <> isodow(date) - 1
     OR is_weekend <> (isodow(date) >= 6)
     OR day_of_month <> day(date)
UNION ALL
SELECT 'X04', date::VARCHAR || ' ' || col, v::VARCHAR, lo::VARCHAR || '..' || hi::VARCHAR
  FROM (SELECT date, 'temp_max_c' AS col, temp_max_c AS v, 15 AS lo, 45 AS hi FROM stg.dim_date_external
        UNION ALL SELECT date, 'temp_min_c',    temp_min_c,    10,  35 FROM stg.dim_date_external
        UNION ALL SELECT date, 'rain_mm',       rain_mm,        0, 300 FROM stg.dim_date_external
        UNION ALL SELECT date, 'rain_open_mm',  rain_open_mm,   0, 300 FROM stg.dim_date_external
        UNION ALL SELECT date, 'humidity_mean', humidity_mean, 10, 100 FROM stg.dim_date_external)
  WHERE v NOT BETWEEN lo AND hi
UNION ALL
SELECT 'X05', date::VARCHAR || ' ' || col, 'NULL', 'value'
  FROM (SELECT date, unnest([
          CASE WHEN month             IS NULL THEN 'month'             END,
          CASE WHEN term              IS NULL THEN 'term'              END,
          CASE WHEN term_phase        IS NULL THEN 'term_phase'        END,
          CASE WHEN season            IS NULL THEN 'season'            END,
          CASE WHEN temp_max_c        IS NULL THEN 'temp_max_c'        END,
          CASE WHEN rain_mm           IS NULL THEN 'rain_mm'           END,
          CASE WHEN rain_open_mm      IS NULL THEN 'rain_open_mm'      END,
          CASE WHEN is_public_holiday IS NULL THEN 'is_public_holiday' END]) AS col
        FROM stg.dim_date_external)
  WHERE col IS NOT NULL
UNION ALL
SELECT 'X06', date::VARCHAR, 'NULL', 'gfs value'
  FROM stg.dim_date_external WHERE gfs_rain_open_mm IS NULL
UNION ALL
-- C01 days are explained if the shop was likely closed for a holiday break
SELECT 'X07', i.record_key, coalesce(e.weekday, '?') || ', off_run ' || coalesce(e.off_run_length, 0),
       'holiday / New Year / Songkran / long break'
  FROM stg.dq_issues i
  LEFT JOIN stg.dim_date_external e ON e.date = i.record_key::DATE
  WHERE i.rule_id = 'C01'
    AND NOT coalesce(e.is_public_holiday OR e.is_new_year OR e.is_songkran
                     OR e.off_run_length >= 3, false);

-- ── 5.4 Rebuild summary (same as 04_dq.sql 4.3) ───────────────────────
CREATE OR REPLACE TABLE stg.dq_summary AS
SELECT r.rule_id, r.table_name, r.description, r.severity, r.default_action,
       count(i.rule_id) AS n_issues,
       list(i.record_key ORDER BY i.record_key) FILTER (WHERE i.rule_id IS NOT NULL)[1:5] AS examples
FROM stg.dq_rules r
LEFT JOIN stg.dq_issues i USING (rule_id)
GROUP BY ALL
ORDER BY r.rule_id;

SELECT CASE WHEN count(*) > 0 THEN error('dq_issues has rule_id not in dq_rules') END
FROM stg.dq_issues ANTI JOIN stg.dq_rules USING (rule_id);

COMMIT;
