import pytest

from asgard.extract import parse_entities_csv


@pytest.mark.phase_b
def test_parse_entities_csv_returns_expected_entities():
    assert parse_entities_csv("customers,orders") == ["customers", "orders"]


@pytest.mark.phase_b
def test_parse_entities_csv_rejects_unknown_entities():
    with pytest.raises(ValueError):
        parse_entities_csv("customers,unknown")


@pytest.mark.phase_b
def test_parse_entities_csv_accepts_extra_allowed_entities():
    entities = parse_entities_csv(
        "customers,ch_electricity_balance_monthly",
        allowed_entities=["customers", "ch_electricity_balance_monthly"],
    )
    assert entities == ["customers", "ch_electricity_balance_monthly"]
