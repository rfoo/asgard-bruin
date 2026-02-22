-- Grain: 1 row per product_id
-- Source: stg.stg_products
WITH source AS (
  SELECT
    product_id,
    sku,
    product_name,
    category,
    brand
  FROM stg.stg_products
),
typed AS (
  SELECT
    substr(sha256(product_id), 1, 16) AS product_key,
    product_id,
    sku,
    product_name,
    category,
    brand
  FROM source
),
final AS (
  SELECT
    product_key,
    product_id,
    sku,
    product_name,
    category,
    brand
  FROM typed
)
SELECT
  product_key,
  product_id,
  sku,
  product_name,
  category,
  brand
FROM final;
