-- Grain: 1 row per month_date_id
-- Source: stg.stg_ch_electricity_balance_monthly
WITH source AS (
  SELECT
    month_date_id,
    year,
    month,
    is_definitive,
    generation_run_of_river_gwh,
    generation_storage_hydro_gwh,
    generation_nuclear_gwh,
    generation_other_gwh,
    generation_thermal_gwh,
    generation_wind_gwh,
    generation_pv_gwh,
    national_generation_gwh,
    pumped_storage_consumption_gwh,
    net_generation_gwh,
    imports_gwh,
    exports_gwh,
    national_consumption_gwh,
    grid_losses_gwh,
    final_consumption_gwh
  FROM stg.stg_ch_electricity_balance_monthly
),
typed AS (
  SELECT
    substr(sha256(CAST(month_date_id AS VARCHAR)), 1, 16) AS electricity_balance_month_key,
    month_date_id,
    year,
    month,
    is_definitive,
    generation_run_of_river_gwh,
    generation_storage_hydro_gwh,
    generation_nuclear_gwh,
    generation_other_gwh,
    generation_thermal_gwh,
    generation_wind_gwh,
    generation_pv_gwh,
    national_generation_gwh,
    pumped_storage_consumption_gwh,
    net_generation_gwh,
    imports_gwh,
    exports_gwh,
    national_consumption_gwh,
    grid_losses_gwh,
    final_consumption_gwh,
    COALESCE(imports_gwh, 0.0) - COALESCE(exports_gwh, 0.0) AS net_imports_gwh,
    (
      COALESCE(net_generation_gwh, 0.0)
      + COALESCE(imports_gwh, 0.0)
      - COALESCE(exports_gwh, 0.0)
      - COALESCE(national_consumption_gwh, 0.0)
    ) AS supply_balance_gap_gwh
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
    electricity_balance_month_key,
    month_date_id,
    year,
    month,
    is_definitive,
    generation_run_of_river_gwh,
    generation_storage_hydro_gwh,
    generation_nuclear_gwh,
    generation_other_gwh,
    generation_thermal_gwh,
    generation_wind_gwh,
    generation_pv_gwh,
    national_generation_gwh,
    pumped_storage_consumption_gwh,
    net_generation_gwh,
    imports_gwh,
    exports_gwh,
    national_consumption_gwh,
    grid_losses_gwh,
    final_consumption_gwh,
    net_imports_gwh,
    supply_balance_gap_gwh
  FROM deduped
)
SELECT
  electricity_balance_month_key,
  month_date_id,
  year,
  month,
  is_definitive,
  generation_run_of_river_gwh,
  generation_storage_hydro_gwh,
  generation_nuclear_gwh,
  generation_other_gwh,
  generation_thermal_gwh,
  generation_wind_gwh,
  generation_pv_gwh,
  national_generation_gwh,
  pumped_storage_consumption_gwh,
  net_generation_gwh,
  imports_gwh,
  exports_gwh,
  national_consumption_gwh,
  grid_losses_gwh,
  final_consumption_gwh,
  net_imports_gwh,
  supply_balance_gap_gwh
FROM final;
