# DuckLake Spike

Ziel: Validieren, dass Storage-Mode `ducklake` reproduzierbar initialisierbar ist.

Ablauf:
1. `./scripts/init_ducklake.sh`
2. `./scripts/spike_ducklake.sh 2026-02-18`
3. Checks und Unit-Tests ausfuehren

Hinweis: Metabase bleibt in Phase 2 weiterhin auf `curated.duckdb` (Serving-Layer).
