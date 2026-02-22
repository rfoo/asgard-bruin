from __future__ import annotations

import pytest

from asgard.build import build_staging, init_duckdb
from asgard.extract import ENTITIES, extract_all_entities
from asgard.source_adapters import CsvSourceAdapter, FixtureSourceAdapter


@pytest.mark.phase_c
def test_build_staging_logs_model_stats_and_optional_skip(tmp_path, capsys):
    pytest.importorskip("duckdb")
    run_date = "2026-02-18"
    raw_dir = tmp_path / "data" / "raw"
    db_path = tmp_path / "data" / "curated.duckdb"

    extract_all_entities(
        data_raw_dir=str(raw_dir),
        run_date=run_date,
        entities=ENTITIES,
        source_adapter=FixtureSourceAdapter(fixtures_root="tests/fixtures/rest"),
    )
    init_duckdb(str(db_path))
    build_staging(db_path=str(db_path), raw_dir=str(raw_dir), run_date=run_date, source="rest")
    output = capsys.readouterr().out

    assert "[build:staging_start]" in output
    assert "model=stg/stg_customers.sql" in output
    assert "model=stg/stg_orders.sql" in output
    assert "[build:model_skip]" in output
    assert "model=stg/stg_ch_electricity_balance_monthly.sql" in output
    assert "[build:staging_end]" in output
    assert "row_count_total=" in output


@pytest.mark.phase_c
def test_build_staging_drops_optional_electricity_table_when_partition_missing(tmp_path):
    duckdb = pytest.importorskip("duckdb")
    raw_dir = tmp_path / "data" / "raw"
    db_path = tmp_path / "data" / "curated.duckdb"

    init_duckdb(str(db_path))

    extract_all_entities(
        data_raw_dir=str(raw_dir),
        run_date="2026-02-18",
        entities=ENTITIES + ["ch_electricity_balance_monthly"],
        source_adapter=CsvSourceAdapter(csv_root="tests/fixtures/csv"),
    )
    build_staging(db_path=str(db_path), raw_dir=str(raw_dir), run_date="2026-02-18", source="csv")

    extract_all_entities(
        data_raw_dir=str(raw_dir),
        run_date="2026-02-19",
        entities=ENTITIES,
        source_adapter=FixtureSourceAdapter(fixtures_root="tests/fixtures/rest"),
    )
    build_staging(db_path=str(db_path), raw_dir=str(raw_dir), run_date="2026-02-19", source="rest")

    conn = duckdb.connect(str(db_path))
    try:
        count = conn.execute("""
            SELECT count(*)
            FROM information_schema.tables
            WHERE table_schema = 'stg' AND table_name = 'stg_ch_electricity_balance_monthly'
            """).fetchone()[0]
    finally:
        conn.close()

    assert int(count) == 0
