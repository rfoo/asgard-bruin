-- Grain: 1 row per date_id
-- Source: mart.fct_orders + mart.fct_order_items
WITH source AS (
  SELECT
    order_date_id AS date_id,
    order_id,
    customer_key,
    order_total_net,
    order_total_gross
  FROM mart.fct_orders
),
typed AS (
  SELECT
    date_id,
    count(DISTINCT order_id) AS orders_count,
    count(DISTINCT customer_key) AS customers_count,
    sum(order_total_net) AS revenue_net,
    sum(order_total_gross) AS revenue_gross,
    CASE WHEN count(DISTINCT order_id) = 0 THEN 0 ELSE sum(order_total_net) / count(DISTINCT order_id) END AS aov_net
  FROM source
  GROUP BY date_id
),
final AS (
  SELECT
    typed.date_id,
    typed.orders_count,
    typed.customers_count,
    typed.revenue_net,
    typed.revenue_gross,
    typed.aov_net,
    COALESCE(items.items_sold, 0) AS items_sold
  FROM typed
  LEFT JOIN (
    SELECT
      order_date_id,
      sum(quantity) AS items_sold
    FROM mart.fct_order_items
    GROUP BY order_date_id
  ) AS items
    ON typed.date_id = items.order_date_id
)
SELECT
  date_id,
  orders_count,
  customers_count,
  revenue_net,
  revenue_gross,
  aov_net,
  items_sold
FROM final;
