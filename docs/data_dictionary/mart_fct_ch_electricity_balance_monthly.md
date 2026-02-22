# mart.fct_ch_electricity_balance_monthly

## Grain
1 row per `month_date_id`

## Owner
Data Engineering

## Refresh
Daily / on-demand

## Columns
- `electricity_balance_month_key`: deterministic surrogate key (sha256 prefix)
- `month_date_id`: month key as `YYYYMM01`
- `year`: reporting year
- `month`: reporting month (`1..12`)
- `is_definitive`: definitive data flag
- `national_generation_gwh`: national generation in GWh
- `net_generation_gwh`: net generation in GWh
- `imports_gwh`: imports in GWh
- `exports_gwh`: exports in GWh
- `national_consumption_gwh`: national consumption in GWh
- `final_consumption_gwh`: final consumption in GWh
- `net_imports_gwh`: `imports_gwh - exports_gwh`
- `supply_balance_gap_gwh`: `net_generation_gwh + imports_gwh - exports_gwh - national_consumption_gwh`
