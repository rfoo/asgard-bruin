import pytest

from asgard.ducklake import build_compaction_command, build_snapshot_expiry_command


@pytest.mark.phase_p2_5
def test_maintenance_builds_snapshot_expiry_command():
    cmd = build_snapshot_expiry_command("catalog.sqlite", 3)
    assert "ducklake_expire_snapshots(3)" in cmd


@pytest.mark.phase_p2_5
def test_maintenance_builds_compaction_command():
    cmd = build_compaction_command("catalog.sqlite")
    assert "ducklake_compact" in cmd
