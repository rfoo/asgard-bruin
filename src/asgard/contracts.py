from __future__ import annotations


def data_dictionary_template(table_name: str) -> str:
    return f"# {table_name}\n\n## Grain\n\n## Owner\n\n## Refresh\n\n## Columns\n"


def validate_data_dictionary_entry(entry: dict[str, str]) -> bool:
    required = ["table", "grain", "owner", "refresh", "columns"]
    for key in required:
        if not entry.get(key):
            raise ValueError(f"missing required field: {key}")
    return True


def schema_contract_diff(expected: dict[str, str], actual: dict[str, str]) -> dict[str, object]:
    expected_keys = list(expected.keys())
    actual_keys = list(actual.keys())
    removed_columns = [col for col in expected_keys if col not in actual]
    type_changes = {
        col: (expected[col], actual[col])
        for col in expected_keys
        if col in actual and expected[col].lower() != actual[col].lower()
    }
    only_order_changes = set(expected_keys) == set(actual_keys) and expected_keys != actual_keys
    return {
        "removed_columns": removed_columns,
        "type_changes": type_changes,
        "only_order_changes": only_order_changes,
        "is_breaking": bool(removed_columns or type_changes),
    }
