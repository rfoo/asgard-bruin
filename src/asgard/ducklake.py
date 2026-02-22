from __future__ import annotations

from dataclasses import dataclass

from .check_specs import not_null_spec, unique_spec
from .contracts import schema_contract_diff
from .storage import connection_target_for_mode, parse_storage_mode


@dataclass(frozen=True)
class RebuildStep:
    entity: str
    source_layer: str


def default_catalog_path(data_dir: str) -> str:
    return f"{data_dir}/ducklake/catalog.sqlite"


def default_data_path(data_dir: str) -> str:
    return f"{data_dir}/ducklake/data"


def validate_extension_version(version: str) -> str:
    if not version or version.lower() == "latest":
        raise ValueError("ducklake extension version must be explicit")
    return version


def storage_mode(mode: str) -> str:
    return parse_storage_mode(mode)


def connection_for_mode(mode: str, duckdb_path: str, ducklake_catalog_path: str):
    return connection_target_for_mode(mode, duckdb_path, ducklake_catalog_path)


def build_rebuild_plan(entities: list[str]) -> list[RebuildStep]:
    return [RebuildStep(entity=entity, source_layer="raw") for entity in entities]


def guard_copy_migration() -> None:
    raise RuntimeError("direct copy migration from curated.duckdb is blocked; use rebuild from raw")


def generate_ducklake_check_specs() -> list[dict[str, object]]:
    return [
        unique_spec("mart.fct_orders", ["order_id"]),
        not_null_spec("mart.fct_orders", "customer_key"),
        {"type": "fk", "from": "mart.fct_orders.customer_key", "to": "mart.dim_customer.customer_key"},
        {"type": "domain", "table": "stg.stg_orders", "column": "order_status"},
    ]


def detect_schema_contract_breaks(expected: dict[str, str], actual: dict[str, str]) -> dict[str, object]:
    return schema_contract_diff(expected, actual)


def build_snapshot_expiry_command(catalog_path: str, older_than_days: int = 7) -> str:
    return f"duckdb '{catalog_path}' -c \"CALL ducklake_expire_snapshots({older_than_days});\""


def build_compaction_command(catalog_path: str) -> str:
    return f"duckdb '{catalog_path}' -c \"CALL ducklake_compact();\""


def validate_maintenance_schedule(schedule: dict[str, str]) -> bool:
    if "daily" not in schedule or "weekly" not in schedule:
        raise ValueError("daily and weekly schedules required")
    return True


def publish_scope_mart_only(objects: list[str]) -> list[str]:
    return [obj for obj in objects if obj.startswith("mart.")]


def build_publish_atomic_swap(source_path: str, target_path: str) -> dict[str, str]:
    return {"source": source_path, "target": target_path, "temp": f"{target_path}.tmp"}


def cutover_env_switch(env_map: dict[str, str]) -> dict[str, str]:
    updated = env_map.copy()
    updated["ASGARD_STORAGE_MODE"] = "ducklake"
    return updated


def cutover_requires_preflight(preflight_ok: bool) -> bool:
    if not preflight_ok:
        raise RuntimeError("preflight checks failed")
    return True


def rollback_env_switch(env_map: dict[str, str]) -> dict[str, str]:
    updated = env_map.copy()
    updated["ASGARD_STORAGE_MODE"] = "duckdb_file"
    return updated


def rollback_allowed_without_data_migration() -> bool:
    return True
