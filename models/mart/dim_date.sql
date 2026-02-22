-- Grain: 1 row per date
-- Source: generated calendar
WITH source AS (
  SELECT date
  FROM generate_series(DATE '2020-01-01', DATE '2030-12-31', INTERVAL 1 DAY) AS t(date)
),
typed AS (
  SELECT
    CAST(strftime(date, '%Y%m%d') AS INTEGER) AS date_id,
    date,
    year(date) AS year,
    quarter(date) AS quarter,
    month(date) AS month,
    week(date) AS week,
    dayofweek(date) AS day_of_week,
    CASE WHEN dayofweek(date) IN (0, 6) THEN TRUE ELSE FALSE END AS is_weekend,
    CASE WHEN date = last_day(date) THEN TRUE ELSE FALSE END AS is_month_end
  FROM source
),
final AS (
  SELECT
    date_id,
    date,
    year,
    quarter,
    month,
    week,
    day_of_week,
    is_weekend,
    is_month_end
  FROM typed
)
SELECT
  date_id,
  date,
  year,
  quarter,
  month,
  week,
  day_of_week,
  is_weekend,
  is_month_end
FROM final;
