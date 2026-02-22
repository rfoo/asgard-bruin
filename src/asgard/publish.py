from __future__ import annotations

from pathlib import Path


def publish_scope_mart_only(objects: list[str]) -> list[str]:
    return [obj for obj in objects if obj.startswith("mart.")]


def build_publish_plan_atomic(source_path: str, target_path: str) -> dict[str, str]:
    temp_target = f"{target_path}.tmp"
    return {"source": source_path, "target": target_path, "temp_target": temp_target}


def execute_publish_plan_atomic(plan: dict[str, str]) -> bool:
    source = Path(plan["source"])
    target = Path(plan["target"])
    temp_target = Path(plan["temp_target"])
    if not source.exists():
        raise FileNotFoundError(f"missing source: {source}")
    temp_target.write_bytes(source.read_bytes())
    temp_target.replace(target)
    return True
