# Raw Conventions

- Partitioning: `data/raw/<source>/<entity>/dt=YYYY-MM-DD/*.parquet`
- Modus: append-only
- `run_date` ist verpflichtend fuer reproduzierbare Runs
- Keine mutierenden Updates auf bestehende Raw-Partitionen

## Source-Namen

- API/Fixture Adapter materialisieren unter `source=rest`
- CSV Adapter materialisiert unter `source=csv`
- Schweizer Strombilanz CSV-Entity: `ch_electricity_balance_monthly`
  - Raw-Pfad: `data/raw/csv/ch_electricity_balance_monthly/dt=YYYY-MM-DD/*.parquet`
  - Staging-Output: `stg.stg_ch_electricity_balance_monthly`

## Expliziter Overwrite-Modus

- Nur ueber `extract --overwrite-mode entity`
- Ohne `--confirm` wird immer ein Dry-Run ausgefuehrt
- Mit `--confirm` wird der komplette Entity-Bereich (`data/raw/<source>/<entity>/`) per Backup-First verschoben
- Keine Hard-Deletes; Backups landen unter `data/backups/raw/<timestamp>/<source>/<entity>/`
