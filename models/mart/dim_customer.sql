-- Grain: 1 row per customer_id
-- Source: stg.stg_customers
WITH source AS (
  SELECT
    customer_id,
    email_normalized,
    country,
    created_at_utc
  FROM stg.stg_customers
),
typed AS (
  SELECT
    substr(sha256(customer_id), 1, 16) AS customer_key,
    customer_id,
    email_normalized AS email,
    country,
    CAST(strftime(created_at_utc::DATE, '%Y%m%d') AS INTEGER) AS created_date_id
  FROM source
),
final AS (
  SELECT
    customer_key,
    customer_id,
    email,
    country,
    created_date_id
  FROM typed
)
SELECT
  customer_key,
  customer_id,
  email,
  country,
  created_date_id
FROM final;
