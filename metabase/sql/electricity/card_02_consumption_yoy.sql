-- Card 02: National consumption year-over-year growth
SELECT
  dd.date AS month_date,
  a.national_consumption_gwh,
  a.consumption_prev_year_gwh,
  a.consumption_yoy_growth_rate
FROM mart.agg_ch_electricity_monthly AS a
JOIN mart.dim_date AS dd
  ON a.month_date_id = dd.date_id
ORDER BY dd.date;
