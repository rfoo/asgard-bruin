-- Grain: 1 row per product_id
-- Source: {{ raw_path }}
WITH source AS (
  SELECT
    CAST(product_id AS VARCHAR) AS product_id,
    CAST(sku AS VARCHAR) AS sku,
    CAST(product_name AS VARCHAR) AS product_name,
    CAST(category AS VARCHAR) AS category,
    CAST(brand AS VARCHAR) AS brand,
    CAST(currency AS VARCHAR) AS currency,
    CAST(list_price AS DOUBLE) AS list_price
  FROM read_parquet({{ raw_path }})
),
typed AS (
  SELECT * FROM source
),
deduped AS (
  SELECT * EXCLUDE (rn)
  FROM (
    SELECT *, row_number() OVER (PARTITION BY product_id ORDER BY sku DESC) AS rn
    FROM typed
  )
  WHERE rn = 1
),
final AS (
  SELECT
    product_id,
    sku,
    product_name,
    category,
    brand,
    currency,
    list_price
  FROM deduped
)
SELECT * FROM final;
