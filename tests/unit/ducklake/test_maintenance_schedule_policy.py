import pytest

from asgard.ducklake import validate_maintenance_schedule


@pytest.mark.phase_p2_5
def test_daily_and_weekly_jobs_are_configured():
    assert validate_maintenance_schedule({"daily": "03:00", "weekly": "sun 04:00"}) is True


@pytest.mark.phase_p2_5
def test_invalid_schedule_configuration_is_rejected():
    with pytest.raises(ValueError):
        validate_maintenance_schedule({"daily": "03:00"})
