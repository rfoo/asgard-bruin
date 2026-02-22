-- Grain: 1 row per order_item_id
-- Source: {{ raw_path }}
WITH source AS (
  SELECT
    CAST(order_id AS VARCHAR) AS order_id,
    CAST(order_item_id AS VARCHAR) AS order_item_id,
    CAST(product_id AS VARCHAR) AS product_id,
    CAST(quantity AS BIGINT) AS quantity,
    CAST(unit_price_gross AS DOUBLE) AS unit_price_gross,
    CAST(unit_price_net AS DOUBLE) AS unit_price_net,
    CAST(discount_amount AS DOUBLE) AS discount_amount,
    CAST(line_total_gross AS DOUBLE) AS line_total_gross,
    CAST(line_total_net AS DOUBLE) AS line_total_net,
    CAST(tax_amount AS DOUBLE) AS tax_amount
  FROM read_parquet({{ raw_path }})
),
typed AS (
  SELECT * FROM source
),
deduped AS (
  SELECT * EXCLUDE (rn)
  FROM (
    SELECT *, row_number() OVER (PARTITION BY order_item_id ORDER BY order_id DESC) AS rn
    FROM typed
  )
  WHERE rn = 1
),
final AS (
  SELECT
    order_id,
    order_item_id,
    product_id,
    quantity,
    unit_price_gross,
    unit_price_net,
    discount_amount,
    line_total_gross,
    line_total_net,
    tax_amount
  FROM deduped
)
SELECT * FROM final;
