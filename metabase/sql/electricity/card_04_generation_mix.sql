-- Card 04: Monthly generation mix (GWh)
SELECT
  dd.date AS month_date,
  f.generation_run_of_river_gwh,
  f.generation_storage_hydro_gwh,
  f.generation_nuclear_gwh,
  f.generation_wind_gwh,
  f.generation_pv_gwh,
  f.generation_thermal_gwh,
  f.generation_other_gwh,
  f.net_generation_gwh
FROM mart.fct_ch_electricity_balance_monthly AS f
JOIN mart.dim_date AS dd
  ON f.month_date_id = dd.date_id
ORDER BY dd.date;
