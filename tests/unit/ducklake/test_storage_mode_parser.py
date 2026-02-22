import pytest

from asgard.ducklake import storage_mode


@pytest.mark.phase_p2_2
def test_storage_mode_accepts_duckdb_file_and_ducklake():
    assert storage_mode("duckdb_file") == "duckdb_file"
    assert storage_mode("ducklake") == "ducklake"


@pytest.mark.phase_p2_2
def test_storage_mode_rejects_unknown_value():
    with pytest.raises(ValueError):
        storage_mode("unknown")
