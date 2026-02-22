from __future__ import annotations

import pytest

from asgard.build import build_marts, build_staging, init_duckdb
from asgard.extract import ENTITIES, extract_all_entities
from asgard.source_adapters import CsvSourceAdapter, FixtureSourceAdapter


@pytest.mark.phase_d
def test_build_marts_creates_electricity_fact_when_staging_table_exists(tmp_path):
    duckdb = pytest.importorskip("duckdb")
    run_date = "2026-02-18"
    raw_dir = tmp_path / "data" / "raw"
    db_path = tmp_path / "data" / "curated.duckdb"

    extract_all_entities(
        data_raw_dir=str(raw_dir),
        run_date=run_date,
        entities=ENTITIES + ["ch_electricity_balance_monthly"],
        source_adapter=CsvSourceAdapter(csv_root="tests/fixtures/csv"),
    )
    init_duckdb(str(db_path))
    build_staging(db_path=str(db_path), raw_dir=str(raw_dir), run_date=run_date, source="csv")
    build_marts(str(db_path))

    conn = duckdb.connect(str(db_path))
    try:
        fact_rows = conn.execute("""
            SELECT month_date_id, net_imports_gwh, supply_balance_gap_gwh
            FROM mart.fct_ch_electricity_balance_monthly
            ORDER BY month_date_id
            """).fetchall()
        agg_rows = conn.execute("""
            SELECT
                month_date_id,
                round(net_import_share, 6),
                round(self_sufficiency_ratio, 6),
                consumption_yoy_growth_rate IS NULL AS yoy_is_null
            FROM mart.agg_ch_electricity_monthly
            ORDER BY month_date_id
            """).fetchall()
    finally:
        conn.close()

    assert fact_rows == [(20240101, 30.0, 0.0), (20240201, -30.0, 0.0)]
    assert agg_rows == [(20240101, 0.007232, 0.992768, True), (20240201, -0.007829, 1.007829, True)]


@pytest.mark.phase_d
def test_build_marts_skips_electricity_fact_when_staging_table_missing(tmp_path):
    duckdb = pytest.importorskip("duckdb")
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

    assert fact_count == 0
    assert agg_count == 0
