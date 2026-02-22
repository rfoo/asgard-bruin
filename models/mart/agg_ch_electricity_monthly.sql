-- Grain: 1 row per month_date_id
-- Source: mart.fct_ch_electricity_balance_monthly
WITH source AS (
  SELECT
    month_date_id,
    year,
    month,
    is_definitive,
    net_generation_gwh,
    imports_gwh,
    exports_gwh,
    national_consumption_gwh,
    final_consumption_gwh,
    net_imports_gwh,
    supply_balance_gap_gwh
  FROM mart.fct_ch_electricity_balance_monthly
),
typed AS (
  SELECT
    month_date_id,
    year,
    month,
    is_definitive,
    net_generation_gwh,
    imports_gwh,
    exports_gwh,
    national_consumption_gwh,
    final_consumption_gwh,
    net_imports_gwh,
    CASE
      WHEN national_consumption_gwh IS NULL OR national_consumption_gwh = 0 THEN NULL
      ELSE net_imports_gwh / national_consumption_gwh
    END AS net_import_share,
    CASE
      WHEN national_consumption_gwh IS NULL OR national_consumption_gwh = 0 THEN NULL
      ELSE net_generation_gwh / national_consumption_gwh
    END AS self_sufficiency_ratio,
    lag(national_consumption_gwh, 12) OVER (ORDER BY month_date_id) AS consumption_prev_year_gwh,
    CASE
      WHEN lag(national_consumption_gwh, 12) OVER (ORDER BY month_date_id) IS NULL
        OR lag(national_consumption_gwh, 12) OVER (ORDER BY month_date_id) = 0
      THEN NULL
      ELSE (
        (national_consumption_gwh - lag(national_consumption_gwh, 12) OVER (ORDER BY month_date_id))
        / lag(national_consumption_gwh, 12) OVER (ORDER BY month_date_id)
      )
    END AS consumption_yoy_growth_rate,
    supply_balance_gap_gwh
  FROM source
),
deduped AS (
  SELECT * EXCLUDE (rn)
  FROM (
    SELECT
      *,
      row_number() OVER (
        PARTITION BY month_date_id
        ORDER BY is_definitive DESC
      ) AS rn
    FROM typed
  )
  WHERE rn = 1
),
final AS (
  SELECT
    month_date_id,
    year,
    month,
    is_definitive,
    net_generation_gwh,
    imports_gwh,
    exports_gwh,
    national_consumption_gwh,
    final_consumption_gwh,
    net_imports_gwh,
    net_import_share,
    self_sufficiency_ratio,
    consumption_prev_year_gwh,
    consumption_yoy_growth_rate,
    supply_balance_gap_gwh
  FROM deduped
)
SELECT
  month_date_id,
  year,
  month,
  is_definitive,
  net_generation_gwh,
  imports_gwh,
  exports_gwh,
  national_consumption_gwh,
  final_consumption_gwh,
  net_imports_gwh,
  net_import_share,
  self_sufficiency_ratio,
  consumption_prev_year_gwh,
  consumption_yoy_growth_rate,
  supply_balance_gap_gwh
FROM final;
