-- Card 03: Monthly supply balance decomposition
SELECT
  dd.date AS month_date,
  f.net_generation_gwh,
  f.net_imports_gwh,
  f.national_consumption_gwh,
  f.supply_balance_gap_gwh
FROM mart.fct_ch_electricity_balance_monthly AS f
JOIN mart.dim_date AS dd
  ON f.month_date_id = dd.date_id
ORDER BY dd.date;
