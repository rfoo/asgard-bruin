-- Grain: 1 row per customer_id (latest)
-- Source: {{ raw_path }}
WITH source AS (
  SELECT
    CAST(customer_id AS VARCHAR) AS customer_id,
    lower(trim(CAST(email AS VARCHAR))) AS email_normalized,
    CAST(created_at_utc AS TIMESTAMP) AS created_at_utc,
    CAST(updated_at_utc AS TIMESTAMP) AS updated_at_utc,
    CAST(country AS VARCHAR) AS country,
    CAST(language AS VARCHAR) AS language,
    COALESCE(CAST(is_deleted AS BOOLEAN), FALSE) AS is_deleted,
    COALESCE(CAST(is_active AS BOOLEAN), TRUE) AS is_active,
    CAST({{ source_system }} AS VARCHAR) AS source_system
  FROM read_parquet({{ raw_path }})
),
typed AS (
  SELECT * FROM source
),
deduped AS (
  SELECT * EXCLUDE (rn)
  FROM (
    SELECT *, row_number() OVER (PARTITION BY customer_id ORDER BY updated_at_utc DESC) AS rn
    FROM typed
  )
  WHERE rn = 1
),
final AS (
  SELECT
    customer_id,
    email_normalized,
    created_at_utc,
    updated_at_utc,
    country,
    language,
    is_deleted,
    is_active,
    source_system
  FROM deduped
)
SELECT * FROM final;
