# Agents.md — Entwicklungsrichtlinien (lokaler Data Stack)

Dieses Dokument ist eine verbindliche Arbeitsanweisung für alle Entwickler/„Agents“ (Mensch oder KI), die am Repository arbeiten.
Ziel: **Clean Code**, **DRY**, **reproduzierbare Pipelines** und **umfassende Tests nach jedem abgeschlossenen Task**.

---

## 1) Grundprinzipien

### 1.1 Clean > Clever
- Bevorzuge **Lesbarkeit** und **Vorhersagbarkeit** vor „cleveren“ Abkürzungen.
- Schreibe Code so, dass ein fremder Entwickler ihn in 3 Monaten ohne Kontext versteht.

### 1.2 Determinismus & Reproduzierbarkeit
- Gleiche Inputs ⇒ gleiche Outputs (insbesondere für `stg`/`mart` Builds).
- Kein versteckter Zustand außerhalb von:
  - `data/raw/` (append-only)
  - `data/curated.duckdb` (rebuildbar)
  - konfigurierbaren Env-Variablen

### 1.3 Small, Modular, Shippable
- Jede Änderung soll einem **abgeschlossenen Task** zuordenbar sein.
- Jeder Task liefert ein **nutzbares Inkrement** (Script, Tabelle, Pipeline, Doku, Tests).

---

## 2) Clean Code Standards

### 2.1 Benennung
- Funktionen/Variablen: klar, präzise, domain-nah (`load_orders_raw`, `build_mart_fct_orders`).
- Tabellen:
  - Staging: `stg_*`
  - Dimensionen: `dim_*`
  - Fakten: `fct_*`
  - Aggregationen: `agg_*`
  - KPIs: `kpi_*`
- Spalten:
  - Surrogate Keys: `*_key`
  - Natural Keys: `*_id`
  - Date Keys: `*_date_id` (int `YYYYMMDD`)
  - Zeitstempel: `*_at_utc`

### 2.2 Struktur (Python)
- Max. Komplexität pro Funktion klein halten:
  - Eine Funktion = eine Verantwortung.
  - Frühe Returns statt tiefer Verschachtelung.
- Typen nutzen (Type Hints), wo es sinnvoll ist.
- Fehlerbehandlung:
  - Verständliche Exceptions, keine stummen Fehler.
  - Logging an den Rändern (I/O), nicht in jeder Hilfsfunktion.

### 2.3 Struktur (SQL)
- **Keine** `SELECT *` in `mart` (stabile Spaltenliste ist Pflicht).
- Jeder Model-File hat:
  1) kurze Kopfzeile mit Grain/Quelle
  2) klaren Aufbau via CTEs (`source` → `clean` → `final`)
- Joins: explizite Join-Keys, keine impliziten Cross-Joins.
- Zeit/Timezone: konsequent **UTC** in `stg`.

### 2.4 Konfiguration & Secrets
- Keine Secrets im Repo.
- Konfiguration ausschließlich über `.env`/Env Vars + dokumentierte Defaults.
- Pfade (z. B. `data/raw`, `data/curated.duckdb`) nicht „wild“ hardcoden — zentral konfigurieren.

### 2.5 Logging
- Kurz, strukturiert, nützlich:
  - Start/Ende eines Tasks
  - Input/Output Pfade
  - Rowcounts/Partitionen
  - Laufzeit
- Kein PII im Log (E-Mails ggf. nur gehasht/gezählt).

---

## 3) DRY-Pattern (ohne Overengineering)

### 3.1 Wiederholung vermeiden, aber nicht abstrahieren um jeden Preis
DRY heißt:
- **Wiederkehrende Logik** wird in wiederverwendbare Bausteine gegossen,
- ohne die Lesbarkeit zu zerstören.

### 3.2 DRY in Python
- Gemeinsame I/O-Operationen als Utilities:
  - `read_source_*`, `write_parquet_partition`, `open_duckdb_connection`
- Wiederkehrende Parameter (z. B. `run_date`) zentral parsen/validieren.
- Für identische Transformationsschritte: kleine, pure Helper Functions.

### 3.3 DRY in SQL
- Wiederkehrende Normalisierungen/Mapping:
  - zentrale Mapping-CTEs oder Views im `stg`-Layer (z. B. status mapping)
- Einheitliche CTE-Namen:
  - `source`, `typed`, `deduped`, `final`
- Shared Definitions:
  - Wenn Logik in 3+ Models vorkommt: **View** im `stg`-Schema oder ein dediziertes „helper“-Model.

### 3.4 DRY in Pipelines (Bruin)
- Standards:
  - gleiche Parameternamen (`run_date`)
  - einheitliche Output-Pfade pro Entity
- Gemeinsame Pipeline-Bausteine/Patterns dokumentieren und wiederverwenden.

---

## 4) Teststrategie (Pflicht)

### 4.1 Testpyramide (lokal)
1) **Unit Tests** (Python): schnell, isoliert, ohne echte Datenmengen
2) **SQL/Data Tests**: Assertions gegen DuckDB (Grain, Nulls, Keys)
3) **Integration/Smoke Test**: End-to-End Lauf (extract → marts → checks)

### 4.2 „Tests nach jedem abgeschlossenen Task“ (verbindlich)
Nach Abschluss **jedes** Tasks muss mindestens Folgendes passieren:

#### A) Automatisierte Tests laufen grün
- Python: `pytest` (oder äquivalent)
- SQL/Data: Assertion Queries / Check-Pipeline
- Keine neuen Warnings/Fehler in Linting (falls aktiv)

#### B) Task-spezifische Akzeptanztests
Beispiele:
- Nach `stg_orders` Task:
  - `order_id` eindeutig
  - `order_status` nur erlaubte Werte
  - Rowcount plausibel vs Raw
- Nach `mart.fct_orders` Task:
  - Grain 1 Zeile pro Order
  - FKs nicht null (oder begründet)
  - Measures plausibel

#### C) Mindestens ein realistischer „Happy Path“ Run
- Ein lokaler Lauf (z. B. `scripts/run_staging.sh` oder `scripts/run_marts.sh`) muss funktionieren.

> Keine Ausnahmen: Wenn Tests fehlen, ist der Task nicht fertig.

### 4.3 Data Tests / Assertions (Mindestumfang)
Für jede neu eingeführte Tabelle im `stg`/`mart`:

- **Uniqueness** des Grains (z. B. `order_id`)
- **Not Null** für Kernkeys (IDs, Date IDs, Surrogate Keys)
- **Referential Integrity** (z. B. Facts → Dims)
- **Value Domain** für enumerierte Felder (z. B. Status)
- Optional: **Plausibilität** (z. B. `net >= 0`, `quantity >= 0`)

### 4.4 Golden Dataset (empfohlen)
- Lege ein kleines, anonymisiertes Sample-Dataset ab (z. B. unter `tests/fixtures/`), das:
  - alle Kernfälle abdeckt (refund/cancel, multiple items, missing values)
- Tests laufen dann deterministisch ohne echte Prod-Daten.

---

## 5) Definition of Done (DoD) pro Task (Checkliste)

Ein Task gilt erst als abgeschlossen, wenn:

- [ ] Funktionalität implementiert
- [ ] Doku aktualisiert (`README`/`docs/`)
- [ ] Unit Tests erweitert/neu (falls Python betroffen)
- [ ] SQL/Data Assertions ergänzt (für neue/angepasste Tabellen)
- [ ] Smoke Test (oder mindestens passender Pipeline-Run) erfolgreich
- [ ] Keine Secrets/PII committed
- [ ] Code ist formatiert und benannt nach Konvention

---

## 6) Qualitäts-Gates (empfohlen, falls Tooling vorhanden)

### 6.1 Lint/Format
- Python: `ruff` + `black` (oder vergleichbar)
- SQL: `sqlfluff` (optional, aber hilfreich)

### 6.2 Pre-commit Hooks (empfohlen)
- format/lint
- detect-secrets (oder ähnliches)
- trailing whitespace / EOF newline

---

## 7) Pull Request / Review Regeln

- PRs klein halten: 1 Task pro PR, wenn möglich.
- PR Beschreibung enthält:
  - Scope & Motivation
  - wie testen (`commands`)
  - Screenshots/Beispiele für neue Tabellen/Output (falls hilfreich)
- Reviewer prüfen:
  - Grain/Keys stimmen
  - DRY/Lesbarkeit ok
  - Tests vorhanden und sinnvoll
  - Keine Daten/Secrets ins Repo geraten

---

## 8) Spezifische Hinweise für diesen Stack

### 8.1 DuckDB Keys
- Surrogate Keys müssen **deterministisch** sein (Rebuild ändert Keys nicht).
- `date_id` als `YYYYMMDD` int, konsistent in allen Facts.

### 8.2 Metabase-Fitness
- `mart` ist das „öffentliche API“ für Dashboards.
- `stg` bleibt technisch und wird nicht als Dashboard-Quelle genutzt.
- KPI-Definitionen in `docs/` dokumentieren (damit Metabase-Charts konsistent bleiben).

### 8.3 duckdb-ui
- Nur als Dev-Werkzeug ansehen.
- Keine „Geschäftslogik“ in UI-Notebooks verstecken — alles gehört in Models/Pipelines.

---

## 9) Standard-Kommandos (Platzhalter, im Repo anpassen)

> Diese Kommandos sind Beispiele. Im Repo sollten `scripts/` oder `make` Targets existieren.

- Init DB:
  - `scripts/init_duckdb.sh`
- Extract/Load:
  - `bruin run pipelines/00_extract_load`
- Staging:
  - `scripts/run_staging.sh`
- Marts:
  - `scripts/run_marts.sh`
- Checks:
  - `bruin run pipelines/90_checks`
- E2E:
  - `scripts/run_all.sh`
- Tests:
  - `pytest`

---

**Ende Agents.md**
