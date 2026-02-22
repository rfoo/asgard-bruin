import pytest

from asgard.ducklake import build_rebuild_plan


@pytest.mark.phase_p2_3
def test_rebuild_plan_reads_only_from_raw_inputs():
    plan = build_rebuild_plan(["orders", "customers"])
    assert all(step.source_layer == "raw" for step in plan)


@pytest.mark.phase_p2_3
def test_rebuild_plan_preserves_entity_execution_order():
    plan = build_rebuild_plan(["orders", "customers"])
    assert [step.entity for step in plan] == ["orders", "customers"]
