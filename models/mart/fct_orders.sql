-- Grain: 1 row per order_id
-- Source: stg.stg_orders + mart.dim_customer
WITH source AS (
  SELECT
    o.order_id,
    o.customer_id,
    o.order_created_at_utc,
    o.paid_at_utc,
    o.order_status,
    o.order_total_gross,
    o.order_total_net,
    o.order_total_tax,
    o.channel
  FROM stg.stg_orders AS o
),
typed AS (
  SELECT
    substr(sha256(source.order_id), 1, 16) AS order_key,
    source.order_id,
    dc.customer_key,
    CAST(strftime(source.order_created_at_utc::DATE, '%Y%m%d') AS INTEGER) AS order_date_id,
    CASE WHEN source.paid_at_utc IS NULL THEN NULL ELSE CAST(strftime(source.paid_at_utc::DATE, '%Y%m%d') AS INTEGER) END AS paid_date_id,
    source.order_total_gross,
    source.order_total_net,
    source.order_total_tax AS tax_amount,
    0.0 AS discount_amount,
    0.0 AS shipping_amount,
    CASE WHEN source.order_status = 'paid' THEN TRUE ELSE FALSE END AS is_paid,
    CASE WHEN source.order_status = 'cancelled' THEN TRUE ELSE FALSE END AS is_cancelled,
    CASE WHEN source.order_status = 'refunded' THEN TRUE ELSE FALSE END AS is_refunded
  FROM source
  LEFT JOIN mart.dim_customer AS dc
    ON source.customer_id = dc.customer_id
),
final AS (
  SELECT
    order_key,
    order_id,
    customer_key,
    order_date_id,
    paid_date_id,
    order_total_gross,
    order_total_net,
    tax_amount,
    discount_amount,
    shipping_amount,
    is_paid,
    is_cancelled,
    is_refunded
  FROM typed
)
SELECT
  order_key,
  order_id,
  customer_key,
  order_date_id,
  paid_date_id,
  order_total_gross,
  order_total_net,
  tax_amount,
  discount_amount,
  shipping_amount,
  is_paid,
  is_cancelled,
  is_refunded
FROM final;
