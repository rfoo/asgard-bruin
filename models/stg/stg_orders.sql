-- Grain: 1 row per order_id
-- Source: {{ raw_path }}
WITH source AS (
  SELECT
    CAST(order_id AS VARCHAR) AS order_id,
    CAST(customer_id AS VARCHAR) AS customer_id,
    lower(trim(CAST(order_status AS VARCHAR))) AS order_status_raw,
    CAST(order_created_at_utc AS TIMESTAMP) AS order_created_at_utc,
    TRY_CAST(NULLIF(trim(CAST(paid_at_utc AS VARCHAR)), '') AS TIMESTAMP) AS paid_at_utc,
    TRY_CAST(NULLIF(trim(CAST(cancelled_at_utc AS VARCHAR)), '') AS TIMESTAMP) AS cancelled_at_utc,
    CAST(currency AS VARCHAR) AS currency,
    CAST(order_total_gross AS DOUBLE) AS order_total_gross,
    CAST(order_total_net AS DOUBLE) AS order_total_net,
    CAST(order_total_tax AS DOUBLE) AS order_total_tax,
    CAST(shipping_country AS VARCHAR) AS shipping_country,
    CAST(channel AS VARCHAR) AS channel,
    CAST({{ source_system }} AS VARCHAR) AS source_system
  FROM read_parquet({{ raw_path }})
),
typed AS (
  SELECT
    order_id,
    customer_id,
    CASE
      WHEN order_status_raw IN ('paid', 'completed') THEN 'paid'
      WHEN order_status_raw IN ('cancelled', 'canceled') THEN 'cancelled'
      WHEN order_status_raw = 'refunded' THEN 'refunded'
      WHEN order_status_raw = 'pending' THEN 'pending'
      ELSE 'unknown'
    END AS order_status,
    order_created_at_utc,
    paid_at_utc,
    cancelled_at_utc,
    currency,
    order_total_gross,
    order_total_net,
    order_total_tax,
    shipping_country,
    channel,
    source_system
  FROM source
),
deduped AS (
  SELECT * EXCLUDE (rn)
  FROM (
    SELECT *, row_number() OVER (PARTITION BY order_id ORDER BY order_created_at_utc DESC) AS rn
    FROM typed
  )
  WHERE rn = 1
),
final AS (
  SELECT
    order_id,
    customer_id,
    order_status,
    order_created_at_utc,
    paid_at_utc,
    cancelled_at_utc,
    currency,
    order_total_gross,
    order_total_net,
    order_total_tax,
    shipping_country,
    channel,
    source_system
  FROM deduped
)
SELECT * FROM final;
