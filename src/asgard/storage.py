from __future__ import annotations

from dataclasses import dataclass

VALID_STORAGE_MODES = {"duckdb_file", "ducklake"}


@dataclass(frozen=True)
class ConnectionTarget:
    mode: str
    target: str


def parse_storage_mode(mode: str) -> str:
    if mode not in VALID_STORAGE_MODES:
        raise ValueError(f"unsupported storage mode: {mode}")
    return mode


def connection_target_for_mode(mode: str, duckdb_path: str, ducklake_catalog_path: str) -> ConnectionTarget:
    normalized = parse_storage_mode(mode)
    target = ducklake_catalog_path if normalized == "ducklake" else duckdb_path
    return ConnectionTarget(mode=normalized, target=target)
