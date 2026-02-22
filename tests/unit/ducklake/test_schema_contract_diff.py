import pytest

from asgard.ducklake import detect_schema_contract_breaks


@pytest.mark.phase_p2_4
def test_contract_detects_type_change_as_breaking():
    diff = detect_schema_contract_breaks({"a": "INT"}, {"a": "VARCHAR"})
    assert diff["is_breaking"] is True


@pytest.mark.phase_p2_4
def test_contract_detects_missing_required_column():
    diff = detect_schema_contract_breaks({"a": "INT", "b": "INT"}, {"a": "INT"})
    assert "b" in diff["removed_columns"]
