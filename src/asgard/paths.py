from __future__ import annotations

from pathlib import Path

from .dates import parse_run_date


def build_partition_path(base_dir: str, source: str, entity: str, run_date: str) -> Path:
    parsed = parse_run_date(run_date)
    return Path(base_dir) / source / entity / f"dt={parsed.isoformat()}"


def ensure_append_only(partition_path: Path) -> None:
    if not partition_path.exists():
        return
    existing = list(partition_path.glob("*.parquet"))
    if existing:
        raise FileExistsError(f"append-only guard: partition already has parquet files: {partition_path}")
