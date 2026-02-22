import pytest

from asgard.config import default_visibility_rules, resolve_metabase_db_path


@pytest.mark.phase_f
def test_metabase_duckdb_path_resolution_uses_env():
    cfg = {"ASGARD_DUCKDB_PATH": "./data/curated.duckdb"}
    assert resolve_metabase_db_path(cfg) == "./data/curated.duckdb"


@pytest.mark.phase_f
def test_metabase_visibility_rules_hide_stg_by_default():
    rules = default_visibility_rules()
    assert "stg" in rules["hidden_schemas"]
    assert "mart" in rules["visible_schemas"]
