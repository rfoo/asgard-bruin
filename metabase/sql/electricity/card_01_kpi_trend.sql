-- Card 01: Net Import Share vs Self-Sufficiency (monthly trend)
SELECT
  dd.date AS month_date,
  a.net_import_share,
  a.self_sufficiency_ratio
FROM mart.agg_ch_electricity_monthly AS a
JOIN mart.dim_date AS dd
  ON a.month_date_id = dd.date_id
ORDER BY dd.date;
