import pytest

from asgard.build import build_fct_orders_grain, compute_agg_revenue_daily


@pytest.mark.phase_d
def test_fct_orders_grain_builder_returns_one_row_per_order():
    rows = [
        {"order_id": "o1", "value": 1},
        {"order_id": "o1", "value": 2},
        {"order_id": "o2", "value": 3},
    ]
    result = build_fct_orders_grain(rows)
    assert len(result) == 2


@pytest.mark.phase_d
def test_agg_revenue_daily_formula_is_consistent():
    rows = [
        {"order_date_id": 20260218, "order_total_net": 10, "order_total_gross": 12},
        {"order_date_id": 20260218, "order_total_net": 20, "order_total_gross": 24},
    ]
    daily = compute_agg_revenue_daily(rows)
    assert daily[20260218]["orders_count"] == 2.0
    assert daily[20260218]["revenue_net"] == 30.0
