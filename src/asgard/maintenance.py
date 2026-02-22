from __future__ import annotations


def build_snapshot_expiry_command(catalog_path: str, older_than_days: int = 7) -> str:
    return f"duckdb '{catalog_path}' -c \"CALL ducklake_expire_snapshots({older_than_days});\""


def build_compaction_command(catalog_path: str) -> str:
    return f"duckdb '{catalog_path}' -c \"CALL ducklake_compact();\""


def validate_maintenance_schedule(schedule: dict[str, str]) -> bool:
    daily = schedule.get("daily")
    weekly = schedule.get("weekly")
    if not daily or not weekly:
        raise ValueError("schedule requires daily and weekly entries")
    return True
