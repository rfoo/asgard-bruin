# Metabase Setup

1. `cd metabase && docker compose up -d`
2. In Metabase DuckDB-Connector nutzen und Datei `data/curated.duckdb` verbinden.
3. Nur `mart` als sichtbares Schema freischalten.
4. `stg` fuer Dashboard-Nutzer ausblenden.

## Dashboard Import (Electricity Pack)

```bash
export METABASE_BASE_URL="http://localhost:3000"
export METABASE_USERNAME="admin@example.com"
export METABASE_PASSWORD="your-password" # pragma: allowlist secret
export METABASE_DATABASE="Asgard DuckDB"

./scripts/import_metabase_electricity_dashboard.sh
```

Dry-run:

```bash
./scripts/import_metabase_electricity_dashboard.sh --dry-run
```
