from __future__ import annotations

import pytest

from asgard.build import build_staging, init_duckdb
from asgard.extract import ENTITIES, extract_all_entities
from asgard.source_adapters import CsvSourceAdapter


@pytest.mark.phase_c
def test_stg_electricity_monthly_maps_columns_and_derives_month_date_id(tmp_path):
    duckdb = pytest.importorskip("duckdb")
    run_date = "2026-02-18"
    raw_dir = tmp_path / "data" / "raw"
    db_path = tmp_path / "data" / "curated.duckdb"

    adapter = CsvSourceAdapter(csv_root="tests/fixtures/csv")
    extract_all_entities(
        data_raw_dir=str(raw_dir),
        run_date=run_date,
        entities=ENTITIES + ["ch_electricity_balance_monthly"],
        source_adapter=adapter,
    )

    init_duckdb(str(db_path))
    build_staging(db_path=str(db_path), raw_dir=str(raw_dir), run_date=run_date, source="csv")

    conn = duckdb.connect(str(db_path))
    try:
        rows = conn.execute("""
            SELECT year, month, month_date_id, is_definitive, source_system
            FROM stg.stg_ch_electricity_balance_monthly
            ORDER BY year, month
            """).fetchall()
    finally:
        conn.close()

    assert rows == [(2024, 1, 20240101, True, "csv"), (2024, 2, 20240201, True, "csv")]


@pytest.mark.phase_c
def test_stg_electricity_monthly_dedup_prefers_definitive_row(tmp_path):
    duckdb = pytest.importorskip("duckdb")
    run_date = "2026-02-18"
    raw_dir = tmp_path / "data" / "raw"
    db_path = tmp_path / "data" / "curated.duckdb"

    adapter = CsvSourceAdapter(csv_root="tests/fixtures/csv")
    extract_all_entities(
        data_raw_dir=str(raw_dir),
        run_date=run_date,
        entities=ENTITIES + ["ch_electricity_balance_monthly"],
        source_adapter=adapter,
    )

    init_duckdb(str(db_path))
    build_staging(db_path=str(db_path), raw_dir=str(raw_dir), run_date=run_date, source="csv")

    conn = duckdb.connect(str(db_path))
    try:
        row = conn.execute("""
            SELECT
                is_definitive,
                generation_run_of_river_gwh,
                net_generation_gwh
            FROM stg.stg_ch_electricity_balance_monthly
            WHERE year = 2024 AND month = 1
            """).fetchone()
    finally:
        conn.close()

    assert row == (True, 1110.0, 4118.0)
