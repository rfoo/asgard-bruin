import pytest

from asgard.config import default_paths, detect_missing_tools


@pytest.mark.phase_a
def test_env_defaults_are_applied_when_missing():
    paths = default_paths("./data")
    assert paths["raw"].endswith("data/raw")
    assert paths["duckdb"].endswith("data/curated.duckdb")
    assert paths["serving_duckdb"].endswith("data/curated.serving.duckdb")


@pytest.mark.phase_a
def test_doctor_detects_missing_required_tools():
    missing = detect_missing_tools(["definitely_missing_tool"], which_func=lambda _tool: None)
    assert missing == ["definitely_missing_tool"]
