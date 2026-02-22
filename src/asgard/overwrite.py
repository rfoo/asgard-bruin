from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass(frozen=True)
class OverwriteSummary:
    mode: str
    confirm: bool
    dry_run: bool
    timestamp: str
    backup_root: str
    targets_total: int
    targets_existing: int
    moved_targets: int
    skipped_targets: int
    files_total: int
    bytes_total: int
    duration_seconds: float


def _utc_timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _path_file_stats(path: Path) -> tuple[int, int]:
    if not path.exists():
        return 0, 0
    if path.is_file():
        return 1, path.stat().st_size
    files = 0
    size = 0
    for item in path.rglob("*"):
        if item.is_file():
            files += 1
            size += item.stat().st_size
    return files, size


def plan_raw_entity_overwrite(data_raw_dir: str, source: str, entities: list[str]) -> list[Path]:
    root = Path(data_raw_dir)
    return [root / source / entity for entity in entities]


def execute_raw_entity_overwrite(
    plan: list[Path],
    backup_root: Path,
    source: str,
    confirm: bool,
    dry_run: bool,
) -> OverwriteSummary:
    started = time.perf_counter()
    timestamp = _utc_timestamp()
    existing_targets = [path for path in plan if path.exists()]

    files_total = 0
    bytes_total = 0
    for path in existing_targets:
        files, size = _path_file_stats(path)
        files_total += files
        bytes_total += size

    moved_targets = 0
    skipped_targets = len(plan) - len(existing_targets)
    if confirm and not dry_run:
        for target in existing_targets:
            entity_name = target.name
            destination = backup_root / timestamp / source / entity_name
            destination.parent.mkdir(parents=True, exist_ok=True)
            target.rename(destination)
            moved_targets += 1

    return OverwriteSummary(
        mode="raw_entity",
        confirm=confirm,
        dry_run=dry_run,
        timestamp=timestamp,
        backup_root=str(backup_root),
        targets_total=len(plan),
        targets_existing=len(existing_targets),
        moved_targets=moved_targets,
        skipped_targets=skipped_targets,
        files_total=files_total,
        bytes_total=bytes_total,
        duration_seconds=time.perf_counter() - started,
    )


def plan_curated_overwrite(duckdb_path: str) -> Path:
    return Path(duckdb_path)


def execute_curated_overwrite(
    plan: Path,
    backup_root: Path,
    confirm: bool,
    dry_run: bool,
) -> OverwriteSummary:
    started = time.perf_counter()
    timestamp = _utc_timestamp()
    existing_targets = [plan] if plan.exists() else []
    files_total, bytes_total = _path_file_stats(plan)
    moved_targets = 0
    skipped_targets = 0 if existing_targets else 1

    if confirm and not dry_run and existing_targets:
        destination = backup_root / timestamp / "curated.duckdb"
        destination.parent.mkdir(parents=True, exist_ok=True)
        plan.rename(destination)
        moved_targets = 1

    return OverwriteSummary(
        mode="curated",
        confirm=confirm,
        dry_run=dry_run,
        timestamp=timestamp,
        backup_root=str(backup_root),
        targets_total=1,
        targets_existing=len(existing_targets),
        moved_targets=moved_targets,
        skipped_targets=skipped_targets,
        files_total=files_total,
        bytes_total=bytes_total,
        duration_seconds=time.perf_counter() - started,
    )
