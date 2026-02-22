import pytest

from asgard.publish import build_publish_plan_atomic, execute_publish_plan_atomic


@pytest.mark.phase_p2_6
def test_publish_uses_temp_target_then_swap(tmp_path):
    source = tmp_path / "source.duckdb"
    target = tmp_path / "target.duckdb"
    source.write_bytes(b"abc")
    plan = build_publish_plan_atomic(str(source), str(target))
    execute_publish_plan_atomic(plan)
    assert target.read_bytes() == b"abc"


@pytest.mark.phase_p2_6
def test_publish_rolls_back_on_failure(tmp_path):
    missing = tmp_path / "missing.duckdb"
    target = tmp_path / "target.duckdb"
    plan = build_publish_plan_atomic(str(missing), str(target))
    with pytest.raises(FileNotFoundError):
        execute_publish_plan_atomic(plan)
