# Lokaler Modern Data Stack (Bruin + DuckDB + duckdb-ui + Metabase)

Diese Spezifikation beschreibt einen **rein lokalen** Modern Data Stack mit:

- **Bruin** (getbruin.com) als Orchestrierung/ELT/Checks
- **DuckDB** als lokale Analytics-Engine und Datenbank-Datei
- **duckdb-ui** als Dev-/Debug-UI für DuckDB
- **Metabase** als UI-Dashboard-Tool (lokal betrieben)

---

## 1) Verwendete Tools & Spezifikationen

### 1.1 Bruin (getbruin.com)
**Rolle:** Orchestrierung + Ingestion + Transformation + Quality Checks + Lineage in einem CLI-Workflow.

**Einsatz im Stack**
- Orchestriert Jobs in klaren Pipelines: **Extract/Load → Staging → Marts → Checks**
- Führt Transformationen aus (SQL/Python) und materialisiert Ergebnisse
- Führt Data-Quality-Checks als „Gates“ aus (z. B. Rowcounts, Null-Rates, Freshness, PK-Unique)

**Empfohlene Konventionen**
- Deterministische Builds (idempotent): Rebuild von `stg`/`mart` jederzeit möglich
- Secrets ausschließlich via Environment Variablen (.env / CI), nicht in Repo

---

### 1.2 DuckDB
**Rolle:** Lokale analytische Engine (embedded) und Compute Layer.

**Einsatz im Stack**
- Transformationen laufen schnell auf lokalen Files (z. B. Parquet)
- Kuratierte Ergebnisse werden in einer **DuckDB DB-Datei** (`curated.duckdb`) gespeichert
- Metabase greift als Dashboard-Layer auf `mart`-Tabellen zu

**Empfehlung**
- **File-first**: Parquet als „Source of Truth“, DuckDB als Transform/Serving
- Schemastruktur: `stg` und `mart` (optional `raw`)

---

### 1.3 duckdb-ui (DuckDB Extension)
**Rolle:** Lokale Web-UI für DuckDB zur Exploration und zum Debugging.

**Einsatz im Stack**
- Ad-hoc Queries, schnelle Dateninspektion, Explain/Profiling
- Entwicklungs- und Troubleshooting-Werkzeug (nicht primär „Production UI“)

**Security-Hinweis**
- Assets können remote geladen werden; bei Offline/On-Prem empfiehlt sich ein kontrolliertes Hosting/Spiegeln der UI-Assets.

---

### 1.4 Metabase (lokal)
**Rolle:** Dashboard- und Self-Service-BI UI.

**Einsatz im Stack**
- Verbindet sich auf die lokale DuckDB-Datei (`curated.duckdb`)
- Dashboards basieren primär auf `mart` (Fakten/Dimensionen/Aggregate)

**Best Practice**
- In Metabase nur `mart` (und ggf. „friendly views“) sichtbar machen
- `stg` verborgen halten, um „Semantik-Leaks“ und inkonsistente KPI-Definitionen zu vermeiden

---

## 2) Lokaler Ansatz (Zielarchitektur)

### 2.1 Leitprinzip
**Bruin orchestriert**, **Parquet ist Raw Source-of-Truth**, **DuckDB ist Transform + Serving**, **Metabase ist Dashboard-UI**, **duckdb-ui ist Dev-Werkbank**.

### 2.2 Lokale Storage-Strategie
- `data/raw/` : append-only, partitioniert (z. B. `dt=YYYY-MM-DD`)
- `data/curated.duckdb` : kuratierte Tabellen/Views (stg + mart)
- optional `data/meta.duckdb` : Run-Logs/Meta (wenn benötigt)

### 2.3 Pipeline-Phasen
1. **Extract/Load**
   - Quellen → Raw Parquet (append-only)
2. **Staging**
   - Raw Parquet → `stg.*` in DuckDB (typisiert, dedupliziert, standardisiert)
3. **Marts**
   - `stg.*` → `mart.*` in DuckDB (Star Schema + Aggregationen/KPIs)
4. **Checks**
   - Validierung von Freshness/Counts/Nulls/Uniqueness/etc.

### 2.4 Empfohlene Projektstruktur
```text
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
      source_a/dt=2026-02-18/*.parquet
      source_b/dt=2026-02-18/*.parquet
    curated.duckdb
  metabase/
    docker-compose.yml
    metabase-data/
  scripts/
    run_local.sh
  logs/
  .env
```

---

## 3) Data Pipeline Diagramm (Mermaid)

```mermaid
flowchart LR
  subgraph S[Sources]
    A[(DB / API / Files)]
  end

  subgraph B[Bruin]
    B1[Extract + Load\n-> raw parquet]
    B2[Transform SQL/Python\n-> DuckDB stg]
    B3[Marts Build\n-> DuckDB mart]
    B4[Data Quality Checks]
  end

  subgraph F[Local Storage]
    P[(data/raw/*.parquet)]
    D[(data/curated.duckdb\nschemas: stg, mart)]
  end

  subgraph U[UIs]
    UI1[duckdb-ui\nDev exploration]
    UI2[Metabase\nDashboards]
  end

  A --> B1 --> P
  P --> B2 --> D
  D --> B3 --> D
  B3 --> B4
  D --> UI1
  D --> UI2
```

---

## 4) Schema-Aufteilung (stg → mart) für Dashboard-Use-Cases

### 4.1 Grundprinzip
- `stg` = technisch sauber: dedupliziert, typisiert, standardisiert
- `mart` = business-fähig: Star Schema (Dims/Facts) + fertige Aggregate/KPIs

---

## 4.2 `stg` Schema (Beispieltabellen)

### `stg_customers`
**Grain:** 1 Zeile pro Customer (letzter Stand)
- `customer_id` (natürlicher Key)
- `email_normalized`
- `created_at_utc`, `updated_at_utc`
- `country`, `language`
- `is_deleted` / `is_active`
- `source_system`

### `stg_products`
**Grain:** 1 Zeile pro Product/SKU
- `product_id`, `sku`
- `product_name`, `category`, `brand`
- `currency`, `list_price`
- optional: `valid_from_utc`, `valid_to_utc` (für SCD2 später)

### `stg_orders`
**Grain:** 1 Zeile pro Order
- `order_id`
- `customer_id`
- `order_status` (normalisiert)
- `order_created_at_utc`, `paid_at_utc`, `cancelled_at_utc`
- `currency`, `order_total_gross`, `order_total_net`, `order_total_tax`
- `shipping_country`, `channel`
- `source_system`

### `stg_order_items`
**Grain:** 1 Zeile pro Order Item
- `order_id`
- `order_item_id` (oder `order_id` + `line_number`)
- `product_id`
- `quantity`
- `unit_price_gross`, `unit_price_net`, `discount_amount`
- `line_total_gross`, `line_total_net`, `tax_amount`

### `stg_payments` (optional)
**Grain:** 1 Zeile pro Payment Transaction
- `payment_id`, `order_id`
- `payment_provider`, `payment_method`
- `amount`, `currency`
- `paid_at_utc`, `status`

---

## 4.3 `mart` Schema (Star Schema)

### Dimensionen

#### `mart.dim_date`
**Grain:** 1 Zeile pro Datum
- `date_id` (int `YYYYMMDD`)
- `date`, `year`, `quarter`, `month`, `week`, `day_of_week`
- `is_weekend`, `is_month_end`

#### `mart.dim_customer`
**Grain:** 1 Zeile pro Customer
- `customer_key` (surrogate key, z. B. hash von `customer_id`)
- `customer_id`
- `email`, `country`, `created_date_id`
- optional: `customer_tier`, `acquisition_channel`

#### `mart.dim_product`
- `product_key`
- `product_id`, `sku`, `product_name`
- `category`, `brand`

#### `mart.dim_channel` (optional)
- `channel_key`
- `channel_name`

---

### Fakten

#### `mart.fct_orders`
**Grain:** 1 Zeile pro Order
- `order_key` (optional)
- `order_id`
- FK: `customer_key`, `order_date_id`, optional `paid_date_id`, optional `channel_key`
- Measures: `order_total_gross`, `order_total_net`, `tax_amount`, `discount_amount`, `shipping_amount`
- Flags: `is_paid`, `is_cancelled`, `is_refunded`

#### `mart.fct_order_items`
**Grain:** 1 Zeile pro Order Item
- `order_id` (oder `order_key`)
- FK: `product_key`, optional `customer_key`, `order_date_id`, optional `channel_key`
- Measures: `quantity`, `line_total_net`, `line_total_gross`, `discount_amount`

---

## 4.4 Aggregationen & KPI-Tabellen/Views (Metabase-freundlich)

### `mart.agg_revenue_daily`
**Grain:** 1 Zeile pro Tag (optional: Channel/Country)
- `date_id`
- optional: `channel_key`, `country`
- `orders_count`
- `customers_count`
- `revenue_net`, `revenue_gross`
- `aov_net` (revenue/orders)
- `items_sold`

### `mart.kpi_funnel_daily` (optional)
- `date_id`
- `orders_created`
- `orders_paid`
- `orders_cancelled`
- `payment_success_rate`

**Faustregel:** Alles, was Dashboards wiederholt brauchen, lieber materialisieren (`agg_*`, `kpi_*`).

---

## 4.5 Naming & Keys (Stabilität für Dashboards)
- Surrogate Keys in Dims: `*_key`
- Natürliche Keys als `*_id` behalten
- Dates als `*_date_id` (`YYYYMMDD`) für Performance und stabile Joins
- `mart` nur mit sprechenden Namen/Spalten, keine „source-only“ Kryptik

---

## 5) Betriebsmodus lokal (Kurzablauf)

1. Metabase starten (z. B. via Docker Compose)
2. Bruin ausführen:
   - `00_extract_load`
   - `10_staging`
   - `20_marts`
   - optional: `90_checks`
3. duckdb-ui bei Bedarf für Debug/Exploration

---

**Ende der Spezifikation**
