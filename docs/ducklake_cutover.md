# DuckLake Cutover

1. Preflight: alle Unit-/SQL-Checks gruen
2. Storage-Mode auf `ducklake`
3. Canary-Lauf
4. Bei Problemen: Rollback auf `duckdb_file`

Rollback benoetigt keine Datenmigration.
