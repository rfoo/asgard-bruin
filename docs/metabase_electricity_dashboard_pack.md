# Metabase Electricity Dashboard Pack

This pack defines a first dashboard set for Swiss electricity KPIs based on:
- `mart.fct_ch_electricity_balance_monthly`
- `mart.agg_ch_electricity_monthly`
- `mart.dim_date`

SQL cards are stored in:
- `metabase/sql/electricity/card_01_kpi_trend.sql`
- `metabase/sql/electricity/card_02_consumption_yoy.sql`
- `metabase/sql/electricity/card_03_supply_balance_gap.sql`
- `metabase/sql/electricity/card_04_generation_mix.sql`

## Field Definitions (Metabase)

Use these display settings in each card:

| Field | Semantic Type | Formatting | Notes |
|---|---|---|---|
| `month_date` | Date | `YYYY-MM` | Use as x-axis, ascending |
| `net_import_share` | Number | Percent (2 decimals) | Keep stored as ratio (0-1) |
| `self_sufficiency_ratio` | Number | Percent (2 decimals) | Keep stored as ratio (0-1) |
| `consumption_yoy_growth_rate` | Number | Percent (2 decimals) | Null for first 12 months |
| `*_gwh` fields | Number | Decimal (1-2 decimals) | Unit in chart title: GWh |

## Card Setup

1. Card: `KPI Trend: Net Imports vs Self-Sufficiency`
- Source SQL: `card_01_kpi_trend.sql`
- Chart: Line
- X-axis: `month_date`
- Y-series: `net_import_share`, `self_sufficiency_ratio`
- Goal: Show dependency between imports and self-sufficiency.

2. Card: `KPI Trend: Consumption YoY`
- Source SQL: `card_02_consumption_yoy.sql`
- Chart: Line
- X-axis: `month_date`
- Y-series: `consumption_yoy_growth_rate`
- Goal: Track demand growth trend. Early months can be `NULL` until 12-month history exists.

3. Card: `Balance Check: Generation + Net Imports vs Consumption`
- Source SQL: `card_03_supply_balance_gap.sql`
- Chart: Combo (bars + line) or multi-line
- X-axis: `month_date`
- Y-series: `net_generation_gwh`, `net_imports_gwh`, `national_consumption_gwh`, `supply_balance_gap_gwh`
- Goal: Keep balance gap visible as data quality and interpretation aid.

4. Card: `Generation Mix (Monthly)`
- Source SQL: `card_04_generation_mix.sql`
- Chart: Stacked area
- X-axis: `month_date`
- Y-series:
  - `generation_run_of_river_gwh`
  - `generation_storage_hydro_gwh`
  - `generation_nuclear_gwh`
  - `generation_wind_gwh`
  - `generation_pv_gwh`
  - `generation_thermal_gwh`
  - `generation_other_gwh`
- Goal: Show structural shift in generation composition.

## Dashboard Layout (recommended)

1. Row 1:
- Card 1 (left)
- Card 2 (right)

2. Row 2:
- Card 3 (full width)

3. Row 3:
- Card 4 (full width)

## Dashboard Filters

Add a dashboard date filter mapped to `month_date` for all four cards.
