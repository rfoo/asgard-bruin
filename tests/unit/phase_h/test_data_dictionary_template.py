import pytest

from asgard.contracts import data_dictionary_template, validate_data_dictionary_entry


@pytest.mark.phase_h
def test_dictionary_template_contains_required_sections():
    template = data_dictionary_template("mart.agg_revenue_daily")
    assert "## Grain" in template
    assert "## Owner" in template
    assert "## Refresh" in template
    assert "## Columns" in template


@pytest.mark.phase_h
def test_dictionary_entry_validator_rejects_missing_grain():
    with pytest.raises(ValueError):
        validate_data_dictionary_entry({"table": "t", "owner": "x", "refresh": "daily", "columns": "c"})
