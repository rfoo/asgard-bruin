-- Grain: 1 row per order_item_id
-- Source: stg.stg_order_items + mart.dim_product + mart.fct_orders
WITH source AS (
  SELECT
    i.order_id,
    i.order_item_id,
    i.product_id,
    i.quantity,
    i.line_total_net,
    i.line_total_gross,
    i.discount_amount
  FROM stg.stg_order_items AS i
),
typed AS (
  SELECT
    source.order_id,
    source.order_item_id,
    dp.product_key,
    fo.customer_key,
    fo.order_date_id,
    source.quantity,
    source.line_total_net,
    source.line_total_gross,
    source.discount_amount
  FROM source
  LEFT JOIN mart.dim_product AS dp
    ON source.product_id = dp.product_id
  LEFT JOIN mart.fct_orders AS fo
    ON source.order_id = fo.order_id
),
final AS (
  SELECT
    order_id,
    order_item_id,
    product_key,
    customer_key,
    order_date_id,
    quantity,
    line_total_net,
    line_total_gross,
    discount_amount
  FROM typed
)
SELECT
  order_id,
  order_item_id,
  product_key,
  customer_key,
  order_date_id,
  quantity,
  line_total_net,
  line_total_gross,
  discount_amount
FROM final;
