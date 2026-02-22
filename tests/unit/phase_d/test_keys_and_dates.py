import pytest

from asgard.dates import to_date_id
from asgard.keys import deterministic_key


@pytest.mark.phase_d
def test_surrogate_key_is_deterministic():
    assert deterministic_key("c-001") == deterministic_key("c-001")


@pytest.mark.phase_d
def test_date_id_conversion_matches_yyyymmdd_int():
    assert to_date_id("2026-02-18") == 20260218
