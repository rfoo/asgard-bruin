# mart.agg_ch_electricity_monthly

## Grain
1 row per `month_date_id`

## Owner
Data Engineering

## Refresh
Daily / on-demand

## Columns
- `month_date_id`: month key as `YYYYMM01`
- `year`: reporting year
- `month`: reporting month (`1..12`)
- `is_definitive`: definitive data flag
- `net_generation_gwh`: net generation in GWh
- `imports_gwh`: imports in GWh
- `exports_gwh`: exports in GWh
- `national_consumption_gwh`: national consumption in GWh
- `final_consumption_gwh`: final consumption in GWh
- `net_imports_gwh`: `imports_gwh - exports_gwh`
- `net_import_share`: `net_imports_gwh / national_consumption_gwh` (if denominator > 0)
- `self_sufficiency_ratio`: `net_generation_gwh / national_consumption_gwh` (if denominator > 0)
- `consumption_prev_year_gwh`: previous-year same-month consumption
- `consumption_yoy_growth_rate`: YoY growth rate vs previous-year same month
- `supply_balance_gap_gwh`: supply-demand balance gap in GWh
