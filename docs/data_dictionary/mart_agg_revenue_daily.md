# mart.agg_revenue_daily

## Grain
1 row per `date_id`

## Owner
Data Engineering

## Refresh
Daily / on-demand

## Columns
- `date_id`: YYYYMMDD int
- `orders_count`: number of orders
- `customers_count`: number of customers
- `revenue_net`: net revenue
- `revenue_gross`: gross revenue
- `aov_net`: average order value (net)
- `items_sold`: sold item quantity
