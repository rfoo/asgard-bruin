# Configuration

Pflichtvariablen:
- `ASGARD_DATA_DIR`
- `ASGARD_DUCKDB_PATH`
- `ASGARD_SERVING_DUCKDB_PATH`
- `ASGARD_DEFAULT_RUN_DATE`
- `ASGARD_STORAGE_MODE`

REST optional:
- `ASGARD_API_BASE_URL`
- `ASGARD_API_TOKEN`
- `ASGARD_API_TIMEOUT_SECONDS`
- `ASGARD_API_PAGE_SIZE`
- `ASGARD_API_MAX_PAGES`
- `ASGARD_API_MAX_RETRIES`
- `ASGARD_API_BACKOFF_INITIAL_SECONDS`
- `ASGARD_API_BACKOFF_FACTOR`
- `ASGARD_API_BACKOFF_MAX_SECONDS`
- `ASGARD_API_CIRCUIT_FAILURE_THRESHOLD`
- `ASGARD_API_CIRCUIT_OPEN_SECONDS`
- `ASGARD_API_CIRCUIT_HALF_OPEN_MAX_REQUESTS`
- `ASGARD_FIXTURES_ROOT`
- `ASGARD_CSV_SOURCE_DIR`
- `ASGARD_CSV_SOURCE_URLS_JSON`
- `ASGARD_TLS_CA_BUNDLE`
- `ASGARD_TLS_INSECURE_SKIP_VERIFY`

DuckLake Phase 2:
- `ASGARD_DUCKLAKE_CATALOG_PATH`
- `ASGARD_DUCKLAKE_DATA_PATH`
- `ASGARD_DUCKLAKE_EXTENSION_VERSION`

Serving Publish:
- `ASGARD_SERVING_DUCKDB_PATH` (Default: `./data/curated.serving.duckdb`)

## Rebuild/Overwrite Betriebsregeln

- Default: append-only (kein Overwrite)
- Raw Overwrite: `asgard.cli extract --overwrite-mode entity [--confirm]`
- Curated Rebuild-Overwrite: `asgard.cli rebuild --overwrite-curated [--confirm]`
- Safety-Guard: ohne `--confirm` immer Dry-Run

## Publish Defaults

- `asgard.cli publish-serving` nutzt ohne Parameter:
  - `source = ASGARD_DUCKDB_PATH`
  - `target = ASGARD_SERVING_DUCKDB_PATH`

## Source-Adapter Pattern

- `extract --source-kind fixture` liest JSON unter `ASGARD_FIXTURES_ROOT`
- `extract --source-kind api` liest REST-Endpunkte (oder fallback Fixtures)
- `extract --source-kind csv` liest lokale CSV-Dateien oder URL-Mappings aus `ASGARD_CSV_SOURCE_URLS_JSON`

Beispiel URL-Mapping:
- `ASGARD_CSV_SOURCE_URLS_JSON={"ch_electricity_balance_monthly":"https://www.uvek-gis.admin.ch/BFE/ogd/35/ogd35_schweizerische_elektrizitaetsbilanz_monatswerte.csv"}`

TLS fuer HTTPS-Quellen:
- `ASGARD_TLS_CA_BUNDLE=/pfad/zu/ca-bundle.pem` (empfohlen)
- `ASGARD_TLS_INSECURE_SKIP_VERIFY=true` (nur lokal zum Debuggen)

### API Robustness

- Pagination: `page` + `page_size` Query-Parameter
- Retry bei `429`, `408`, `5xx` und Netzwerkfehlern
- `Retry-After` wird respektiert, sonst exponentieller Backoff
- Sicherheitslimit ueber `ASGARD_API_MAX_PAGES`
- Circuit-Breaker oeffnet nach `ASGARD_API_CIRCUIT_FAILURE_THRESHOLD` Fehlern
- Bei offenem Circuit werden Requests fail-fast abgelehnt fuer `ASGARD_API_CIRCUIT_OPEN_SECONDS`
- Half-open Probe-Limit ueber `ASGARD_API_CIRCUIT_HALF_OPEN_MAX_REQUESTS`
