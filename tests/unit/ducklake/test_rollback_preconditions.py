import pytest

from asgard.ducklake import rollback_allowed_without_data_migration, rollback_env_switch


@pytest.mark.phase_p2_7
def test_rollback_sets_storage_mode_to_duckdb_file():
    updated = rollback_env_switch({"ASGARD_STORAGE_MODE": "ducklake"})
    assert updated["ASGARD_STORAGE_MODE"] == "duckdb_file"


@pytest.mark.phase_p2_7
def test_rollback_is_allowed_without_data_migration():
    assert rollback_allowed_without_data_migration() is True
