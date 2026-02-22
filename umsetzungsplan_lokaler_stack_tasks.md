# Umsetzungsplan als modulare Entwickler-Tasks (lokaler Stack: Bruin + DuckDB + duckdb-ui + Metabase)

Dieser Plan zerlegt die Zielarchitektur in **modulare, abgeschlossene Tasks** (kleine Lieferpakete), die ein Entwickler nacheinander umsetzen kann.
Jeder Task enthält **Scope**, **Deliverables**, **Akzeptanzkriterien** und **Abhängigkeiten**.

> Annahmen:
> - rein lokal, kein Cloud-Deployment
> - Raw-Daten werden file-first als Parquet persistiert
> - kuratierte Daten in `data/curated.duckdb` mit Schemas `stg` und `mart`
> - Metabase als Dashboard-UI (lokal, idealerweise via Docker)

---

## 0) Definition of Done (DoD) – gilt für alle Tasks
- Änderungen sind **im Git** versioniert (inkl. SQL/Python/Configs).
- Task liefert ein **laufendes Artefakt** (Script, Pipeline, Tabelle, Dashboard, Doku).
- Lokale Ausführung ist reproduzierbar (frisches Checkout + 1–2 Commands).
- Kurze Doku im Repo ergänzt (README Abschnitt oder `docs/`).

---

## Phase A – Projekt- und Laufzeit-Bootstrap

### A1 — Repository-Struktur & Konventionen
**Scope**
- Projektstruktur anlegen und Naming-Konventionen festlegen.

**Deliverables**
- Ordnerstruktur:
  ```
  project/
    bruin.yml
    pipelines/
      00_extract_load/
      10_staging/
      20_marts/
      90_checks/
    models/
      stg/
      mart/
    data/
      raw/
      curated.duckdb
    metabase/
      docker-compose.yml
      metabase-data/
    scripts/
    docs/
    .env.example
    .gitignore
    README.md
  ```
- `README.md` mit Quickstart („wie starte ich Metabase“, „wie runne ich Pipelines“).

**Akzeptanzkriterien**
- Repo lässt sich clonen, `README` erklärt lokale Steps klar.
- `.gitignore` schützt `data/` (außer Beispieldateien).

**Abhängigkeiten**
- Keine.

---

### A2 — Lokales Environment & Dependency Management
**Scope**
- Python-Umgebung (für Bruin/Jobs/Connectors) reproduzierbar machen.

**Deliverables**
- Entscheidung & Setup: `uv` oder `poetry` (oder `requirements.txt` + `venv`).
- Lockfile/Pinning vorhanden.
- `scripts/bootstrap.sh` (oder `make bootstrap`) für Setup.

**Akzeptanzkriterien**
- Frischer Rechner: `bootstrap` installiert alles ohne manuelle Nacharbeit.

**Abhängigkeiten**
- A1.

---

### A3 — Metabase lokal via Docker Compose
**Scope**
- Metabase lokal startbar machen und persistent speichern.

**Deliverables**
- `metabase/docker-compose.yml` mit:
  - Metabase Container
  - Persistente Volumes (`metabase-data/`)
- `README` Abschnitt „Metabase starten“.

**Akzeptanzkriterien**
- `docker compose up -d` startet Metabase erreichbar im Browser.
- Restart verliert keine Metabase-Konfiguration (Persistenz ok).

**Abhängigkeiten**
- A1.

---

### A4 — DuckDB Betriebsdateien & Basiskonfiguration
**Scope**
- `curated.duckdb` initialisieren, Schemas anlegen, Basis-PRAGMAs.

**Deliverables**
- `scripts/init_duckdb.sql`:
  - `CREATE SCHEMA IF NOT EXISTS stg;`
  - `CREATE SCHEMA IF NOT EXISTS mart;`
  - optional: PRAGMA/Settings (z. B. threads, memory limit)
- `scripts/init_duckdb.sh` (ruft DuckDB CLI auf)

**Akzeptanzkriterien**
- Script erzeugt `data/curated.duckdb` deterministisch.
- Schemas existieren.

**Abhängigkeiten**
- A1.

---

## Phase B – Ingestion (Raw → Parquet)

### B1 — Raw-Landing-Konvention & Partitionschema
**Scope**
- Standards definieren: Dateinamen, Partitionierung, Metadata.

**Deliverables**
- Doku in `docs/raw_conventions.md`:
  - `data/raw/<source>/<entity>/dt=YYYY-MM-DD/*.parquet`
  - Guidelines: append-only, immutable
- optional: `data/raw/_manifest/` Konzept (z. B. run_id, file list)

**Akzeptanzkriterien**
- Ein Teammitglied versteht in 2 Minuten, wo Raw-Daten liegen und wie Partitionen aufgebaut sind.

**Abhängigkeiten**
- A1.

---

### B2 — Erste Quelle anbinden: Extract/Load Job (Minimal)
**Scope**
- Eine konkrete Quelle (DB/API/File) → Parquet Landing.

**Deliverables**
- Pipeline `pipelines/00_extract_load/<source>_<entity>.yml` (oder Bruin Task-Definition)
- Output-Parquet in `data/raw/...` für einen Tag/Batch
- Logging: Anzahl Records, Laufzeit, Output-Pfad

**Akzeptanzkriterien**
- Ein Kommando erzeugt Raw-Parquet für eine definierte Entity.
- Wiederholter Run erzeugt entweder neue Partition (neues dt) oder ist idempotent (gleicher dt, gleiche Daten).

**Abhängigkeiten**
- A2, B1.

---

### B3 — Ingestion-Erweiterung: Mehr Entities + Run-Parameter
**Scope**
- Mehr Raw-Entities (z. B. customers, products, orders, order_items).

**Deliverables**
- Pro Entity ein klarer Bruin-Task
- Parameterisierung (z. B. `--date` / `run_date`)
- Standardisierte Logs/Metadaten je Task

**Akzeptanzkriterien**
- `run_date` steuert, welche Partition erzeugt wird.
- Alle Entities landen im konsistenten Raw-Pfadformat.

**Abhängigkeiten**
- B2.

---

## Phase C – Staging Layer (Parquet → DuckDB stg)

### C1 — Staging-Model: `stg_customers`
**Scope**
- Typisierung, Deduping, Standardisierung.

**Deliverables**
- `models/stg/stg_customers.sql`
- Materialisierung nach `stg.stg_customers` in `curated.duckdb`

**Akzeptanzkriterien**
- Primary-Natural-Key (`customer_id`) ist eindeutig (Check).
- Zeitfelder UTC, E-Mails normalisiert.

**Abhängigkeiten**
- B2 (mind. customers raw).

---

### C2 — Staging-Model: `stg_products`
**Deliverables**
- `models/stg/stg_products.sql` → `stg.stg_products`

**Akzeptanzkriterien**
- `product_id` (oder SKU) eindeutig.
- Kategorien/Brands standardisiert (keine leeren Strings, null-handling).

**Abhängigkeiten**
- B3 (products raw).

---

### C3 — Staging-Model: `stg_orders`
**Deliverables**
- `models/stg/stg_orders.sql` → `stg.stg_orders`
- Status-Normalisierung (mapping)

**Akzeptanzkriterien**
- `order_id` eindeutig.
- `order_status` entspricht einer kontrollierten Werteliste.

**Abhängigkeiten**
- B3 (orders raw).

---

### C4 — Staging-Model: `stg_order_items`
**Deliverables**
- `models/stg/stg_order_items.sql` → `stg.stg_order_items`

**Akzeptanzkriterien**
- Grain ist eindeutig (order_item_id oder order_id+line_number).
- Summen/Quantities plausibel (>= 0; optional).

**Abhängigkeiten**
- B3 (order_items raw).

---

### C5 — Staging Orchestration (Bruin DAG)
**Scope**
- Bruin-Pipeline `10_staging` definiert Dependencies & Build-Reihenfolge.

**Deliverables**
- `pipelines/10_staging/pipeline.yml` (oder entsprechende Bruin-Struktur)
- `scripts/run_staging.sh`

**Akzeptanzkriterien**
- Ein Kommando baut alle `stg` Tabellen in korrekter Reihenfolge.
- Rebuild ist idempotent.

**Abhängigkeiten**
- C1–C4.

---

## Phase D – Mart Layer (DuckDB stg → DuckDB mart)

### D1 — `mart.dim_date` Generator
**Scope**
- Kalendertabelle erzeugen.

**Deliverables**
- `models/mart/dim_date.sql` (oder generator script)
- Parametrisierbarer Zeitraum (z. B. 5 Jahre zurück/ вперед)

**Akzeptanzkriterien**
- `date_id` = `YYYYMMDD` int, eindeutig.
- Alle abgeleiteten Attribute vorhanden.

**Abhängigkeiten**
- A4.

---

### D2 — `mart.dim_customer`
**Deliverables**
- `models/mart/dim_customer.sql` → `mart.dim_customer`
- `customer_key` (surrogate, deterministisch: hash/uuidv5 etc.)

**Akzeptanzkriterien**
- `customer_key` stabil (rebuild ändert Keys nicht).
- Join zu Facts via `customer_key` funktioniert.

**Abhängigkeiten**
- C1, D1.

---

### D3 — `mart.dim_product`
**Deliverables**
- `models/mart/dim_product.sql` → `mart.dim_product`

**Akzeptanzkriterien**
- `product_key` stabil.
- Kategorie/Brand als Dimensionattribute sauber.

**Abhängigkeiten**
- C2.

---

### D4 — `mart.dim_channel` (optional, wenn Channel-Feld existiert)
**Deliverables**
- `models/mart/dim_channel.sql` → `mart.dim_channel`

**Akzeptanzkriterien**
- Jede Channel-Ausprägung in Orders ist in der Dimension enthalten.

**Abhängigkeiten**
- C3.

---

### D5 — `mart.fct_orders`
**Deliverables**
- `models/mart/fct_orders.sql` → `mart.fct_orders`

**Akzeptanzkriterien**
- Grain: 1 Zeile pro Order.
- Foreign Keys (`customer_key`, `order_date_id`, optional `channel_key`) sind nicht-null (oder begründet null).
- Measures konsistent (z. B. `net + tax = gross` optionaler Check).

**Abhängigkeiten**
- C3, D1, D2, optional D4.

---

### D6 — `mart.fct_order_items`
**Deliverables**
- `models/mart/fct_order_items.sql` → `mart.fct_order_items`

**Akzeptanzkriterien**
- Grain: 1 Zeile pro Order Item.
- FK zu `product_key`, `order_date_id` konsistent.

**Abhängigkeiten**
- C4, D1, D3, optional D4.

---

### D7 — Aggregationen/KPIs: `mart.agg_revenue_daily`
**Deliverables**
- `models/mart/agg_revenue_daily.sql` → `mart.agg_revenue_daily`

**Akzeptanzkriterien**
- Grain: 1 Zeile pro `date_id` (oder pro `date_id` × channel/country).
- Kennzahlen stimmen mit Facts (Plausibilitätscheck: Sum Facts = Aggregate).

**Abhängigkeiten**
- D5, D6.

---

### D8 — Mart Orchestration (Bruin DAG)
**Deliverables**
- `pipelines/20_marts/pipeline.yml`
- `scripts/run_marts.sh`

**Akzeptanzkriterien**
- Ein Kommando baut `mart` vollständig.
- Rebuild bleibt stabil (Keys/Grains).

**Abhängigkeiten**
- D1–D7.

---

## Phase E – Data Quality & Validierung

### E1 — Check-Library: Standard Assertions
**Scope**
- Minimaler Satz an Checks pro Layer.

**Deliverables**
- `pipelines/90_checks/` mit Checks:
  - Unique: `customer_id`, `order_id`, Item Grain
  - Not null: Keys/FKs in mart
  - Freshness: newest `dt` vorhanden (wenn relevant)
  - Rowcount regression (optional)
- Standardisierte „fail fast“ Ausgabe

**Akzeptanzkriterien**
- Checks schlagen bei absichtlichem Datenfehler reproduzierbar fehl.
- Checks laufen in < 1–2 Minuten für lokale Datenmengen (Richtwert).

**Abhängigkeiten**
- C5, D8.

---

### E2 — „Smoke Test“ Pipeline (End-to-End)
**Scope**
- Ein End-to-End Lauf (extract → marts → checks) als Standardkommando.

**Deliverables**
- `scripts/run_all.sh` oder `make run`
- Einheitliche Exit-Codes

**Akzeptanzkriterien**
- Ein Befehl führt alles durch und endet erfolgreich bei gültigen Daten.

**Abhängigkeiten**
- B2/B3, C5, D8, E1.

---

## Phase F – UIs & Developer Workflow

### F1 — duckdb-ui Dev Workflow
**Scope**
- Standard-Commands zum Starten und Debuggen dokumentieren.

**Deliverables**
- `docs/duckdb_ui.md` mit:
  - wie man `curated.duckdb` öffnet
  - wie man `stg`/`mart` browsed
  - Beispielqueries (Top 5)
- optional: `scripts/start_duckdb_ui.sh`

**Akzeptanzkriterien**
- Ein Entwickler kann in < 60 Sekunden Daten ansehen und eine Query ausführen.

**Abhängigkeiten**
- A4, D8.

---

### F2 — Metabase Datenquelle (DuckDB) + Modellierungsregeln
**Scope**
- Metabase mit `curated.duckdb` verbinden und „nur mart“ als Standard.

**Deliverables**
- `docs/metabase_setup.md`:
  - DuckDB verbinden (Pfad/Volume)
  - Empfehlungen: Sichtbarkeit, Naming, Collections
- optional: Views im DB:
  - `mart.vw_*` als „friendly views“ für Metabase

**Akzeptanzkriterien**
- Metabase kann `mart.*` browsen und einfache Charts erstellen.
- `stg` ist standardmäßig verborgen (oder klar gekennzeichnet).

**Abhängigkeiten**
- A3, D8.

---

### F3 — Erste Dashboards (MVP)
**Scope**
- 2–3 Kern-Dashboards als MVP.

**Deliverables**
- Dashboard-Ideen (Beispiele):
  1) Revenue & Orders (daily) auf `mart.agg_revenue_daily`
  2) Product Performance (Top SKUs) auf `mart.fct_order_items`/`dim_product`
  3) Customer Overview (new vs returning) auf `mart.fct_orders`/`dim_customer`
- Doku: `docs/dashboards.md` (Welche Tabellen, welche KPI-Definition)

**Akzeptanzkriterien**
- Dashboards funktionieren mit Filter (date range, channel).
- KPI-Definitionen sind dokumentiert.

**Abhängigkeiten**
- F2, D7.

---

## Phase G – Wartbarkeit, Performance, Reproduzierbarkeit

### G1 — Parameterisierung & Konfig
**Scope**
- Einheitliche Konfiguration über `.env` + Bruin envs.

**Deliverables**
- `.env.example` (keine Secrets)
- `docs/config.md` (welche Variablen wofür)

**Akzeptanzkriterien**
- Wechsel zwischen dev/prod-local (falls nötig) via Env möglich.

**Abhängigkeiten**
- A2.

---

### G2 — Performance-Basics (lokal)
**Scope**
- DuckDB Performance-Standards in SQL-Modellen.

**Deliverables**
- Doku: `docs/performance.md`:
  - wann materialisieren vs view
  - incremental patterns (falls genutzt)
  - empirische Richtwerte (z. B. Partitionierung nach dt)
- optional: `ANALYZE`/Statistiken step

**Akzeptanzkriterien**
- Mart-Build bleibt bei typischer Datengröße „angenehm schnell“ (subjektiv, aber messbar).

**Abhängigkeiten**
- D8.

---

### G3 — Backfill & Rebuild Strategy
**Scope**
- Nachvollziehbares Reprocessing für vergangene Tage.

**Deliverables**
- `scripts/backfill.sh --from YYYY-MM-DD --to YYYY-MM-DD`
- Doku: was wird überschrieben (stg/mart) vs append-only (raw)

**Akzeptanzkriterien**
- Backfill läuft deterministisch (gleiche Inputs → gleiche Outputs).
- Keine „hidden state“-Abhängigkeiten.

**Abhängigkeiten**
- E2.

---

## Phase H – Optional: Qualität & Governance „Light“

### H1 — Data Dictionary pro Mart-Tabelle
**Scope**
- Minimaler Katalog in Markdown.

**Deliverables**
- `docs/data_dictionary/`:
  - je `mart.*` Tabelle eine Markdown-Seite
  - Spaltenbeschreibung + Grain + Refresh-Frequenz + Owner

**Akzeptanzkriterien**
- Metabase-Nutzer versteht, welche Tabelle wofür ist.

**Abhängigkeiten**
- D8, F2.

---

### H2 — „Contract Checks“ (Schema/Types)
**Scope**
- Strengere Validierung, dass Schema nicht unbemerkt bricht.

**Deliverables**
- Checks: erwartete Spaltenliste/Typen für `mart.*`
- Optional: Schema-Snapshots (diffbar)

**Akzeptanzkriterien**
- Breaking Changes werden früh erkannt.

**Abhängigkeiten**
- E1.

---

## Empfohlene Reihenfolge (kritischer Pfad)
1. A1 → A2 → A3 → A4
2. B1 → B2 → B3
3. C1–C4 → C5
4. D1–D7 → D8
5. E1 → E2
6. F1 → F2 → F3
7. G1 → G3 (+ G2 parallel)
8. H1/H2 optional

---

## Minimaler MVP (wenn du schnell „erste Dashboards“ willst)
- A1–A4
- B2 (eine Entity) + B3 (orders/order_items mindestens)
- C3/C4 (orders/order_items)
- D1, D3, D5, D6, D7
- F2, F3
- E1 (nur Kernchecks)

Damit kannst du innerhalb kurzer Zeit bereits Dashboards auf **`mart.agg_revenue_daily`** bauen.
