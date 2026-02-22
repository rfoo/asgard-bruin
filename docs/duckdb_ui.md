# duckdb-ui Workflow

Minimal lokal:

```bash
duckdb ./data/curated.duckdb
```

Beispielqueries:
- `SELECT count(*) FROM stg.stg_orders;`
- `SELECT * FROM mart.agg_revenue_daily ORDER BY date_id DESC LIMIT 20;`
