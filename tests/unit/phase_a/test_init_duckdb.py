from pathlib import Path

import pytest

from asgard.build import init_duckdb


@pytest.mark.phase_a
def test_init_sql_contains_required_schemas():
    sql_path = Path("scripts/init_duckdb.sql")
    sql_text = sql_path.read_text(encoding="utf-8")
    assert "CREATE SCHEMA IF NOT EXISTS stg" in sql_text
    assert "CREATE SCHEMA IF NOT EXISTS mart" in sql_text


@pytest.mark.phase_a
def test_init_is_idempotent(tmp_path):
    db_path = tmp_path / "test.duckdb"
    init_duckdb(str(db_path))
    init_duckdb(str(db_path))
    assert db_path.exists()
