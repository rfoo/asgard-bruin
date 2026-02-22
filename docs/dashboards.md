# Dashboard MVP

## Revenue Daily
- Quelle: `mart.agg_revenue_daily`
- KPIs: `revenue_net`, `orders_count`, `aov_net`

## Product Performance
- Quelle: `mart.fct_order_items` + `mart.dim_product`
- KPIs: `quantity`, `line_total_net`

## Swiss Electricity Monthly
- Quelle: `mart.agg_ch_electricity_monthly`
- KPIs: `net_import_share`, `self_sufficiency_ratio`, `consumption_yoy_growth_rate`
- Metabase Card Pack: `docs/metabase_electricity_dashboard_pack.md`
- Auto-Import Script: `scripts/import_metabase_electricity_dashboard.sh`
