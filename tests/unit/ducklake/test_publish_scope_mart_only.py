import pytest

from asgard.ducklake import publish_scope_mart_only


@pytest.mark.phase_p2_6
def test_publish_includes_only_mart_schema_objects():
    scoped = publish_scope_mart_only(["mart.fct_orders", "stg.stg_orders"])
    assert scoped == ["mart.fct_orders"]


@pytest.mark.phase_p2_6
def test_publish_excludes_stg_schema_objects():
    scoped = publish_scope_mart_only(["stg.stg_orders"])
    assert scoped == []
