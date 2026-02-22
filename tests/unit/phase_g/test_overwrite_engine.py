import pytest

from asgard.overwrite import (
    execute_curated_overwrite,
    execute_raw_entity_overwrite,
    plan_curated_overwrite,
    plan_raw_entity_overwrite,
)


@pytest.mark.phase_g
def test_plan_raw_entity_overwrite_returns_entity_paths(tmp_path):
    plan = plan_raw_entity_overwrite(str(tmp_path / "raw"), source="rest", entities=["customers", "orders"])
    assert plan == [tmp_path / "raw" / "rest" / "customers", tmp_path / "raw" / "rest" / "orders"]


@pytest.mark.phase_g
def test_execute_raw_entity_overwrite_no_confirm_is_noop(tmp_path):
    entity_root = tmp_path / "raw" / "rest" / "customers"
    entity_root.mkdir(parents=True)
    (entity_root / "dt=2026-02-18").mkdir(parents=True)
    (entity_root / "dt=2026-02-18" / "part.parquet").write_text("x", encoding="utf-8")

    summary = execute_raw_entity_overwrite(
        plan=[entity_root],
        backup_root=tmp_path / "backups" / "raw",
        source="rest",
        confirm=False,
        dry_run=True,
    )

    assert summary.moved_targets == 0
    assert entity_root.exists()


@pytest.mark.phase_g
def test_execute_raw_entity_overwrite_confirm_moves_directory(tmp_path):
    entity_root = tmp_path / "raw" / "rest" / "orders"
    entity_root.mkdir(parents=True)
    (entity_root / "dt=2026-02-18").mkdir(parents=True)
    (entity_root / "dt=2026-02-18" / "part.parquet").write_text("x", encoding="utf-8")

    summary = execute_raw_entity_overwrite(
        plan=[entity_root],
        backup_root=tmp_path / "backups" / "raw",
        source="rest",
        confirm=True,
        dry_run=False,
    )

    moved_path = tmp_path / "backups" / "raw" / summary.timestamp / "rest" / "orders"
    assert summary.moved_targets == 1
    assert moved_path.exists()
    assert not entity_root.exists()


@pytest.mark.phase_g
def test_plan_curated_overwrite_returns_exact_path(tmp_path):
    db_path = tmp_path / "curated.duckdb"
    assert plan_curated_overwrite(str(db_path)) == db_path


@pytest.mark.phase_g
def test_execute_curated_overwrite_no_confirm_is_noop(tmp_path):
    db_path = tmp_path / "curated.duckdb"
    db_path.write_text("stub", encoding="utf-8")

    summary = execute_curated_overwrite(
        plan=db_path,
        backup_root=tmp_path / "backups" / "curated",
        confirm=False,
        dry_run=True,
    )

    assert summary.moved_targets == 0
    assert db_path.exists()


@pytest.mark.phase_g
def test_execute_curated_overwrite_confirm_moves_file(tmp_path):
    db_path = tmp_path / "curated.duckdb"
    db_path.write_text("stub", encoding="utf-8")

    summary = execute_curated_overwrite(
        plan=db_path,
        backup_root=tmp_path / "backups" / "curated",
        confirm=True,
        dry_run=False,
    )

    moved = tmp_path / "backups" / "curated" / summary.timestamp / "curated.duckdb"
    assert summary.moved_targets == 1
    assert moved.exists()
    assert not db_path.exists()
