import pytest

from asgard.contracts import schema_contract_diff


@pytest.mark.phase_h
def test_schema_contract_diff_detects_removed_column():
    diff = schema_contract_diff({"a": "int", "b": "varchar"}, {"a": "int"})
    assert diff["is_breaking"] is True
    assert diff["removed_columns"] == ["b"]


@pytest.mark.phase_h
def test_schema_contract_diff_ignores_column_order_only_changes():
    diff = schema_contract_diff({"a": "int", "b": "varchar"}, {"b": "varchar", "a": "int"})
    assert diff["is_breaking"] is False
    assert diff["only_order_changes"] is True
