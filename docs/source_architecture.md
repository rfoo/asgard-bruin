# Source Architecture Pattern

## Ziel

Einheitliches Ingestion-Pattern fuer unterschiedliche Quelltypen ohne Änderungen am Downstream.

## Pattern

- Interface: `SourceAdapter`
- Implementierungen:
  - `FixtureSourceAdapter`
  - `ApiSourceAdapter`
  - `CsvSourceAdapter` (lokal + Remote-URL-Mapping)
- Resolver: `resolve_source_adapter(source_kind=...)`

Code: `src/asgard/source_adapters.py`.

## Datenfluss

1. CLI waehlt Adapter per `--source-kind`.
2. Adapter liefert `fetch_records(entity, run_date)`.
3. Extract schreibt Raw Parquet nach `data/raw/<source>/<entity>/dt=...`.
4. Staging liest mit passendem `--source` (`rest` oder `csv`).

## CSV-Adapter Verhalten

- Prioritaet 1: lokale Datei `ASGARD_CSV_SOURCE_DIR/<entity>.csv`
- Prioritaet 2: Remote-URL aus `ASGARD_CSV_SOURCE_URLS_JSON`
- Delimiter wird automatisch gesnifft (`,`, `;`, `\\t`, `|`)
- HTTPS TLS konfigurierbar via `ASGARD_TLS_CA_BUNDLE` oder `ASGARD_TLS_INSECURE_SKIP_VERIFY`
- Beispiel-Entity aus Default-Config:
  - `ch_electricity_balance_monthly` -> UVEK/BFE OGD CSV
  - Staging-Model: `stg.stg_ch_electricity_balance_monthly`
  - Mart-Model: `mart.fct_ch_electricity_balance_monthly`
  - KPI-Aggregat: `mart.agg_ch_electricity_monthly`

## API-Adapter Verhalten

- Paginierung ueber `page` und `page_size`
- Unterstuetzte Payload-Varianten:
  - `[{...}, {...}]`
  - `{ \"items\": [...], \"next_page\": 2 }`
  - `{ \"items\": [...], \"pagination\": {\"has_next\": true} }`
- Retry-Policy:
  - Retries fuer `429`, `408`, `5xx`, `URLError`
  - `Retry-After` Header hat Vorrang
  - sonst exponentieller Backoff (konfigurierbar)
- Circuit-Breaker:
  - State-Machine `closed -> open -> half_open -> closed`
  - fail-fast waehrend `open`
  - begrenzte Probe-Requests in `half_open`
- Observability:
  - API-Lauf schreibt zusammengefasste Metriken im Log (`[api-observability] ...`)

## Data Checks fuer Strombilanz

Wenn `stg.stg_ch_electricity_balance_monthly` vorhanden ist, laufen zusaetzlich:
- Uniqueness auf `(year, month)`
- Not Null auf `year`, `month`, `month_date_id`
- Domain-Check `month in 1..12`
- Plausibilitaet: Kern-Energiemasse nicht negativ
- Not Null auf Mart-Core-Feldern in `mart.fct_ch_electricity_balance_monthly`
  (`electricity_balance_month_key`, `month_date_id`, `year`, `month`, `is_definitive`)
- Not Null auf Mart-Core-Feldern in `mart.agg_ch_electricity_monthly`
  (`month_date_id`, `year`, `month`, `is_definitive`)
- FK-Check `mart.fct_ch_electricity_balance_monthly.month_date_id -> mart.dim_date.date_id`
- FK-Check `mart.agg_ch_electricity_monthly.month_date_id -> mart.dim_date.date_id`

## Build Observability

- `build_staging` und `build_marts` loggen Start/Ende mit Dauer.
- Pro SQL-Model wird Zieltabelle, Rowcount und Laufzeit geloggt.
- Optionale Modelle werden mit Skip-Grund geloggt
  (z. B. fehlende Raw-Partition oder fehlende Abhaengigkeitstabelle).
- Wenn eine optionale Raw-Partition fehlt, wird eine bestehende optionale
  Staging-Tabelle entfernt (verhindert stale Data zwischen Runs).
- Wenn die optionale Staging-Abhaengigkeit fehlt, werden bestehende optionale
  Mart-Tabellen ebenfalls entfernt (deterministischer Rebuild-Zustand).

## Kompatibilitaet

- Default bleibt `fixture` und nutzt `source=rest`.
- Bestehende Runs bleiben damit unveraendert.
