import pytest

from asgard.config import build_duckdb_ui_command


@pytest.mark.phase_f
def test_duckdb_ui_command_builder_uses_curated_db_path():
    command = build_duckdb_ui_command("./data/curated.duckdb")
    assert command[1] == "./data/curated.duckdb"


@pytest.mark.phase_f
def test_duckdb_ui_command_rejects_empty_db_path():
    with pytest.raises(ValueError):
        build_duckdb_ui_command("")
