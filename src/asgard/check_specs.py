from __future__ import annotations


def unique_spec(table: str, columns: list[str]) -> dict[str, object]:
    if not columns:
        raise ValueError("columns must not be empty")
    return {"type": "unique", "table": table, "columns": columns}


def not_null_spec(table: str, column: str) -> dict[str, object]:
    return {"type": "not_null", "table": table, "column": column}
