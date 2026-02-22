-- Grain: 1 row per (year, month)
-- Source: {{ raw_path }}
WITH source AS (
  SELECT
    TRY_CAST(Jahr AS INTEGER) AS year,
    TRY_CAST(Monat AS INTEGER) AS month,
    TRY_CAST(Definitiv AS INTEGER) AS definitive_flag,
    TRY_CAST(Erzeugung_Laufwerk_GWh AS DOUBLE) AS generation_run_of_river_gwh,
    TRY_CAST(Erzeugung_Speicherwerk_GWh AS DOUBLE) AS generation_storage_hydro_gwh,
    TRY_CAST(Erzeugung_Kernkraftwerk_GWh AS DOUBLE) AS generation_nuclear_gwh,
    TRY_CAST(Erzeugung_andere_GWh AS DOUBLE) AS generation_other_gwh,
    TRY_CAST(Erzeugung_Thermische_GWh AS DOUBLE) AS generation_thermal_gwh,
    TRY_CAST(Erzeugung_Windkraft_GWh AS DOUBLE) AS generation_wind_gwh,
    TRY_CAST(Erzeugung_Photovoltaik_GWh AS DOUBLE) AS generation_pv_gwh,
    TRY_CAST(Landeserzeugung_GWh AS DOUBLE) AS national_generation_gwh,
    TRY_CAST(Verbrauch_Speicherpumpen_GWh AS DOUBLE) AS pumped_storage_consumption_gwh,
    TRY_CAST(Erzeugung_netto_GWh AS DOUBLE) AS net_generation_gwh,
    TRY_CAST(Einfuhr_GWh AS DOUBLE) AS imports_gwh,
    TRY_CAST(Ausfuhr_GWh AS DOUBLE) AS exports_gwh,
    TRY_CAST(Landesverbrauch_GWh AS DOUBLE) AS national_consumption_gwh,
    TRY_CAST(Verluste_GWh AS DOUBLE) AS grid_losses_gwh,
    TRY_CAST(Endverbrauch_GWh AS DOUBLE) AS final_consumption_gwh,
    CAST({{ source_system }} AS VARCHAR) AS source_system
  FROM read_parquet({{ raw_path }})
),
typed AS (
  SELECT
    year,
    month,
    (year * 10000) + (month * 100) + 1 AS month_date_id,
    COALESCE(definitive_flag, 0) = 1 AS is_definitive,
    definitive_flag,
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
    source_system
  FROM source
),
deduped AS (
  SELECT * EXCLUDE (rn)
  FROM (
    SELECT
      *,
      row_number() OVER (
        PARTITION BY year, month
        ORDER BY COALESCE(definitive_flag, 0) DESC, month_date_id DESC
      ) AS rn
    FROM typed
  )
  WHERE rn = 1
),
final AS (
  SELECT
    year,
    month,
    month_date_id,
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
    source_system
  FROM deduped
)
SELECT * FROM final;
