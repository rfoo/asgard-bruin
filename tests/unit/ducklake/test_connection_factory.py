import pytest

from asgard.ducklake import connection_for_mode


@pytest.mark.phase_p2_2
def test_connection_factory_returns_ducklake_connection_for_mode():
    target = connection_for_mode("ducklake", "a.duckdb", "catalog.sqlite")
    assert target.target == "catalog.sqlite"


@pytest.mark.phase_p2_2
def test_connection_factory_returns_duckdb_file_connection_for_mode():
    target = connection_for_mode("duckdb_file", "a.duckdb", "catalog.sqlite")
    assert target.target == "a.duckdb"
