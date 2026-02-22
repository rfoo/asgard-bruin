from __future__ import annotations

import pytest

from asgard.build import build_marts, build_staging, init_duckdb
from asgard.checks import run_standard_checks
from asgard.extract import ENTITIES, extract_all_entities
from asgard.source_adapters import CsvSourceAdapter, FixtureSourceAdapter


@pytest.mark.phase_e
def test_run_standard_checks_logs_observability_without_electricity(tmp_path, capsys):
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
    build_marts(str(db_path))
    capsys.readouterr()

    run_standard_checks(str(db_path))
    output = capsys.readouterr().out

    assert "[checks:start]" in output
    assert "checks_total=" in output
    assert "include_electricity_monthly=false" in output
    assert "include_electricity_mart=false" in output
    assert "include_electricity_agg=false" in output
    assert "[checks:end]" in output
    assert "duration_seconds=" in output


@pytest.mark.phase_e
def test_run_standard_checks_logs_observability_with_electricity(tmp_path, capsys):
    pytest.importorskip("duckdb")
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
    capsys.readouterr()

    run_standard_checks(str(db_path))
    output = capsys.readouterr().out

    assert "[checks:start]" in output
    assert "include_electricity_monthly=true" in output
    assert "include_electricity_mart=true" in output
    assert "include_electricity_agg=true" in output
    assert "[checks:end]" in output
