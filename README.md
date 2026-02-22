# Asgard Local Data Stack

Lokaler Modern Data Stack mit DuckDB als Serving-Layer, optionaler DuckLake-Phase-2 und festen Quality-Gates.

## Quickstart

```bash
./scripts/bootstrap.sh
./scripts/doctor.sh
./scripts/init_duckdb.sh
./scripts/run_extract_load.sh --run-date 2026-02-18
./scripts/run_staging.sh --run-date 2026-02-18
./scripts/run_marts.sh --run-date 2026-02-18
./scripts/run_checks.sh
```

Oder End-to-End:

```bash
./scripts/run_all.sh --run-date 2026-02-18
```

## Source Pattern (API + CSV)

Der Extract-Layer nutzt ein Adapter-Pattern mit drei Modi:
- `--source-kind fixture` (Default, lokale JSON-Fixtures)
- `--source-kind api` (REST API, fallback auf Fixtures wenn `ASGARD_API_BASE_URL` leer)
- `--source-kind csv` (lokale CSV-Dateien + optionale Remote-CSV-URL je Entity)

API-Modus beinhaltet Pagination + Retry/Backoff (inkl. `429 Retry-After`) sowie Circuit-Breaker + Observability-Logs.

Beispiele:

```bash
./scripts/run_extract_load.sh --run-date 2026-02-18 --source-kind api
./scripts/run_extract_load.sh --run-date 2026-02-18 --source-kind csv
./scripts/run_all.sh --run-date 2026-02-18 --source-kind csv
./scripts/run_extract_load.sh --run-date 2026-02-18 --source-kind csv --entities ch_electricity_balance_monthly
```

Staging fuer die Schweizer Strombilanz:

```bash
uv run asgard extract --run-date 2026-02-18 --source-kind csv --entities customers,products,orders,order_items,ch_electricity_balance_monthly
uv run asgard staging --run-date 2026-02-18 --source csv
uv run asgard checks
```

Neues Staging-Model: `stg.stg_ch_electricity_balance_monthly` (Grain: 1 Zeile pro `year, month`).
Neues Mart-Model: `mart.fct_ch_electricity_balance_monthly` (Grain: 1 Zeile pro `month_date_id`).
Neues KPI-Aggregat: `mart.agg_ch_electricity_monthly` (z. B. `net_import_share`, `self_sufficiency_ratio`, `consumption_yoy_growth_rate`).

Build-Observability:
- `staging`/`marts` loggen pro Model Rowcount + Laufzeit sowie Start/Ende-Dauer.
- `checks` loggt Check-Anzahl, aktivierte Electricity-Checks und Gesamtdauer.

Bei HTTPS-Zertifikatsproblemen:

```bash
export ASGARD_TLS_CA_BUNDLE="/path/to/ca-bundle.pem"
# nur temporär lokal:
export ASGARD_TLS_INSECURE_SKIP_VERIFY=true
```

## Append-Only Default

`extract` ist standardmäßig append-only. Wenn eine Partition bereits existiert, schlägt der Lauf bewusst fehl.

## Expliziter Overwrite-Modus (Raw)

Dry-run (keine Mutation):

```bash
./scripts/run_extract_load.sh \
  --run-date 2026-02-18 \
  --entities customers,orders \
  --overwrite-mode entity
```

Ausführung (Backup-First + Overwrite):

```bash
./scripts/run_extract_load.sh \
  --run-date 2026-02-18 \
  --entities customers,orders \
  --overwrite-mode entity \
  --confirm
```

Backups landen unter `data/backups/raw/<timestamp>/rest/<entity>/`.

## Rebuild-Modus (Curated)

Dry-run (keine Mutation):

```bash
./scripts/rebuild.sh --run-date 2026-02-18 --overwrite-curated
```

Ausführung (Backup-First + Rebuild):

```bash
./scripts/rebuild.sh --run-date 2026-02-18 --overwrite-curated --confirm
```

Backups landen unter `data/backups/curated/<timestamp>/curated.duckdb`.

## Publish Serving DB

```bash
./scripts/publish_serving_duckdb.sh
```

Defaults:
- Source: `ASGARD_DUCKDB_PATH`
- Target: `ASGARD_SERVING_DUCKDB_PATH` (Default `./data/curated.serving.duckdb`)

## Projektstruktur

- `src/asgard/`: Python-Logik und CLI
- `scripts/`: ausfuehrbare Einstiegspunkte
- `models/stg`, `models/mart`: SQL-Modelle
- `pipelines/`: Bruin-Pipeline-Definitionen
- `tests/unit/`: Unit-Tests mit Phase-Markern
- `tests/fixtures/rest/`: deterministische API-Fixtures

## Unit-Test-Gates pro Phase

```bash
./scripts/test_phase_gate.sh --phase phase_a
./scripts/test_phase_gate.sh --phase phase_p2_1
```

## Lint/Format (empfohlen)

```bash
./scripts/lint.sh
```

## Pre-commit Hooks (empfohlen)

```bash
./scripts/setup_precommit.sh
uv run --extra dev pre-commit run --all-files
```

## Metabase lokal starten

```bash
cd metabase
docker compose up -d
../scripts/import_metabase_electricity_dashboard.sh --dry-run
```

Details: `docs/metabase_setup.md`.
