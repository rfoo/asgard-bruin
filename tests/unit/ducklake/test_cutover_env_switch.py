import pytest

from asgard.ducklake import cutover_env_switch, cutover_requires_preflight


@pytest.mark.phase_p2_7
def test_cutover_sets_storage_mode_to_ducklake():
    updated = cutover_env_switch({"ASGARD_STORAGE_MODE": "duckdb_file"})
    assert updated["ASGARD_STORAGE_MODE"] == "ducklake"


@pytest.mark.phase_p2_7
def test_cutover_requires_preflight_pass():
    with pytest.raises(RuntimeError):
        cutover_requires_preflight(False)
