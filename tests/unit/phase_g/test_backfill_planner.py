import pytest

from asgard.dates import date_range_inclusive


@pytest.mark.phase_g
def test_backfill_generates_inclusive_date_range():
    days = date_range_inclusive("2026-02-17", "2026-02-18")
    assert len(days) == 2
    assert days[0].isoformat() == "2026-02-17"
    assert days[1].isoformat() == "2026-02-18"


@pytest.mark.phase_g
def test_backfill_rejects_from_after_to():
    with pytest.raises(ValueError):
        date_range_inclusive("2026-02-18", "2026-02-17")
