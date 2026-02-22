# Umsetzungsplan: Lokaler Modern Data Stack + DuckLake Phase 2

## Kurzfassung
Das Projekt wird in einer stabilen Basisphase (lokale DuckDB-Datei als Serving-Layer) umgesetzt und danach um eine kontrollierte DuckLake-Phase-2 erweitert.
Alle Phasen haben harte Qualitäts-Gates mit Unit-Tests, SQL/Data-Checks und Smoke-Runs.

## Ausgangslage
- Zielarchitektur und Konventionen sind in `Agents.md` und `lokaler_modern_data_stack.md` beschrieben.
- Aktueller Repository-Stand ist dokumentationsgetrieben; Implementierungsartefakte fehlen.
- DoD aus `Agents.md` ist verbindlich: reproduzierbar, deterministisch, getestet, dokumentiert.

## Phase 1 bis Phase 9 (Basis-Stack)

### Phase 1: Bootstrap und Standards
**Ergebnis**: reproduzierbares Projektgerüst.
- `README.md`, `.env.example`, `.gitignore`, `pyproject.toml`, `bruin.yml`
- `scripts/bootstrap.sh`, `scripts/doctor.sh`

**Akzeptanz**
- Frisches Checkout + Bootstrap funktioniert ohne manuelle Nacharbeit.
- Doctor-Checks auf Tooling enden mit Exit-Code 0.

### Phase 2: DuckDB-Initialisierung
**Ergebnis**: deterministische Initialisierung von `data/curated.duckdb`.
- `scripts/init_duckdb.sql`, `scripts/init_duckdb.sh`
- Schemas: `stg`, `mart`

**Akzeptanz**
- Idempotente Mehrfachausführung.

### Phase 3: Extract/Load (Raw Parquet)
**Ergebnis**: Kern-Entities landen append-only in Parquet.
- `pipelines/00_extract_load/`
- `scripts/run_extract_load.sh`
- `docs/raw_conventions.md`

**Akzeptanz**
- Standardpfad: `data/raw/<source>/<entity>/dt=YYYY-MM-DD/*.parquet`
- Deterministischer Output pro `run_date`.

### Phase 4: Staging Layer
**Ergebnis**: standardisierte `stg`-Tabellen.
- `models/stg/stg_customers.sql`
- `models/stg/stg_products.sql`
- `models/stg/stg_orders.sql`
- `models/stg/stg_order_items.sql`
- `pipelines/10_staging/`, `scripts/run_staging.sh`

**Akzeptanz**
- Grain-Unique je Tabelle.
- UTC-Felder konsistent.
- Value-Domain für Status erfüllt.

### Phase 5: Mart Layer
**Ergebnis**: Dashboard-fähiges Star Schema.
- `models/mart/dim_date.sql`
- `models/mart/dim_customer.sql`
- `models/mart/dim_product.sql`
- `models/mart/fct_orders.sql`
- `models/mart/fct_order_items.sql`
- `models/mart/agg_revenue_daily.sql`
- `pipelines/20_marts/`, `scripts/run_marts.sh`

**Akzeptanz**
- Deterministische `*_key`.
- `*_date_id` als `YYYYMMDD` int.
- Facts/Aggregationen fachlich konsistent.

### Phase 6: Data Quality Gates
**Ergebnis**: automatisierte Checks.
- `pipelines/90_checks/`
- `scripts/run_checks.sh`
- `tests/sql/`

**Akzeptanz**
- Unique, Not-Null, FK-Integrität, Domain, Plausibilität.
- Fehler werden reproduzierbar erkannt.

### Phase 7: Unit + Integration + Smoke
**Ergebnis**: vollständige Testpyramide.
- `tests/unit/`, `tests/fixtures/`
- `scripts/run_all.sh`

**Akzeptanz**
- `pytest` grün.
- E2E-Lauf (`extract -> staging -> marts -> checks`) grün.

### Phase 8: UI Enablement
**Ergebnis**: lokale Nutzbarkeit in Metabase und duckdb-ui.
- `metabase/docker-compose.yml`
- `docs/metabase_setup.md`
- `docs/duckdb_ui.md`
- `docs/dashboards.md`

**Akzeptanz**
- Metabase kann `mart.*` verwenden.
- `stg` ist verborgen/technisch markiert.

### Phase 9: Betrieb & Governance
**Ergebnis**: wartbarer, reproduzierbarer Betrieb.
- `scripts/backfill.sh`
- `docs/config.md`
- `docs/data_dictionary/`

**Akzeptanz**
- Deterministischer Backfill.
- Dokumentierte KPI- und Tabellensemantik.

## Phase 10: DuckLake (Phase 2)

### P2.1 Technischer Spike
- `scripts/init_ducklake.sh`
- `scripts/spike_ducklake.sh`
- `docs/ducklake_spike.md`

### P2.2 Storage-Mode als Interface
- Env: `ASGARD_STORAGE_MODE=duckdb_file|ducklake`
- Env: `ASGARD_DUCKLAKE_CATALOG_PATH`, `ASGARD_DUCKLAKE_DATA_PATH`, `ASGARD_DUCKLAKE_EXTENSION_VERSION`

### P2.3 Rebuild-Migration
- Kein Copy-Move aus `curated.duckdb`.
- Rebuild ausschließlich aus `data/raw/`.

### P2.4 Check-Härtung
- Erweiterte Check-Suite wegen fehlender klassischer DB-Constraints.

### P2.5 Wartung
- `scripts/run_ducklake_maintenance.sh`
- Snapshot Expiry, Compaction, Cleanup.

### P2.6 Serving-Stabilität
- Metabase bleibt zunächst auf `curated.duckdb`.
- Publish-Job synchronisiert `mart.*` aus DuckLake in Serving-Layer.

### P2.7 Cutover/Rollback
- Cutover über Env-Switch.
- Rollback in Minuten über Rückschalten auf `duckdb_file`.

## Verbindliche Unit-Test-Gates (nach jeder Phase)
Jede Phase ist erst abgeschlossen, wenn beide Befehle grün sind:

1. `pytest -m <phase_marker> -q`
2. `pytest tests/unit -q`

### Marker-Konvention
- Basisphasen: `phase_a`, `phase_b`, `phase_c`, `phase_d`, `phase_e`, `phase_f`, `phase_g`, `phase_h`
- DuckLake Phase 2: `phase_p2_1` bis `phase_p2_7`

## Definition of Done je Phase
- Funktionalität implementiert
- Doku aktualisiert
- Unit-Tests ergänzt
- SQL/Data-Checks ergänzt
- Passender Smoke-/Pipeline-Run erfolgreich
- Keine Secrets/PII im Repo
- Naming/Format gemäß Konvention

## Annahmen
1. UTC als Standardzeitzone für alle Timestamps.
2. `pytest` als Test-Runner.
3. Full-Rebuild als Basis, inkrementell erst nach stabiler Baseline.
4. DuckLake wird erst nach stabiler Basisphase aktiviert.
