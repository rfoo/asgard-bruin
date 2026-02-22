from __future__ import annotations

import pytest

from asgard.build import build_marts, build_staging, init_duckdb
from asgard.extract import ENTITIES, extract_all_entities
from asgard.source_adapters import CsvSourceAdapter, FixtureSourceAdapter


@pytest.mark.phase_d
def test_build_marts_logs_model_stats_and_dependency_skip(tmp_path, capsys):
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
    capsys.readouterr()

    build_marts(str(db_path))
    output = capsys.readouterr().out

    assert "[build:marts_start]" in output
    assert "model=mart/dim_date.sql" in output
    assert "model=mart/fct_orders.sql" in output
    assert "[build:model_skip]" in output
    assert "missing_dependency" in output
    assert "[build:marts_end]" in output
    assert "row_count_total=" in output


@pytest.mark.phase_d
def test_build_marts_drops_optional_electricity_tables_when_dependency_missing(tmp_path):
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
    build_marts(str(db_path))

    extract_all_entities(
        data_raw_dir=str(raw_dir),
        run_date="2026-02-19",
        entities=ENTITIES,
        source_adapter=FixtureSourceAdapter(fixtures_root="tests/fixtures/rest"),
    )
    build_staging(db_path=str(db_path), raw_dir=str(raw_dir), run_date="2026-02-19", source="rest")
    build_marts(str(db_path))

    conn = duckdb.connect(str(db_path))
    try:
        fact_count = conn.execute("""
            SELECT count(*)
            FROM information_schema.tables
            WHERE table_schema = 'mart' AND table_name = 'fct_ch_electricity_balance_monthly'
            """).fetchone()[0]
        agg_count = conn.execute("""
            SELECT count(*)
            FROM information_schema.tables
            WHERE table_schema = 'mart' AND table_name = 'agg_ch_electricity_monthly'
            """).fetchone()[0]
    finally:
        conn.close()

    assert int(fact_count) == 0
    assert int(agg_count) == 0
