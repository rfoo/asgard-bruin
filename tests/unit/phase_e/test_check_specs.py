import pytest

from asgard.check_specs import not_null_spec, unique_spec
from asgard.checks import build_standard_data_check_specs


@pytest.mark.phase_e
def test_unique_check_spec_contains_required_fields():
    spec = unique_spec("mart.fct_orders", ["order_id"])
    assert spec["type"] == "unique"
    assert spec["table"] == "mart.fct_orders"


@pytest.mark.phase_e
def test_not_null_check_spec_contains_required_fields():
    spec = not_null_spec("mart.fct_orders", "customer_key")
    assert spec["type"] == "not_null"
    assert spec["column"] == "customer_key"


@pytest.mark.phase_e
def test_standard_data_check_specs_include_electricity_rules_when_enabled():
    specs = build_standard_data_check_specs(
        include_electricity_monthly=True,
        include_electricity_mart=True,
        include_electricity_agg=True,
    )
    messages = [message for _, message in specs]
    assert "stg.stg_ch_electricity_balance_monthly grain must be unique per (year, month)" in messages
    assert "stg.stg_ch_electricity_balance_monthly.month outside domain 1..12" in messages
    assert "mart.fct_ch_electricity_balance_monthly core fields must not be null" in messages
    assert "mart.fct_ch_electricity_balance_monthly.month_date_id -> mart.dim_date.date_id reference broken" in messages
    assert "mart.agg_ch_electricity_monthly core fields must not be null" in messages
    assert "mart.agg_ch_electricity_monthly.month_date_id -> mart.dim_date.date_id reference broken" in messages


@pytest.mark.phase_e
def test_standard_data_check_specs_skip_electricity_rules_by_default():
    specs = build_standard_data_check_specs(include_electricity_monthly=False)
    messages = [message for _, message in specs]
    assert all("stg.stg_ch_electricity_balance_monthly" not in message for message in messages)
    assert all("mart.fct_ch_electricity_balance_monthly" not in message for message in messages)
    assert all("mart.agg_ch_electricity_monthly" not in message for message in messages)


@pytest.mark.phase_e
def test_standard_data_check_specs_always_include_date_fk_checks_for_orders():
    specs = build_standard_data_check_specs(include_electricity_monthly=False)
    messages = [message for _, message in specs]
    assert "mart.fct_orders.order_date_id -> mart.dim_date.date_id reference broken" in messages
    assert "mart.fct_order_items.order_date_id -> mart.dim_date.date_id reference broken" in messages
