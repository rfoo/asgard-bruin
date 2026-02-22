import pytest

from asgard.build import dedupe_records_latest


@pytest.mark.phase_c
def test_dedup_keeps_latest_record_by_updated_at_utc():
    rows = [
        {"customer_id": "c1", "updated_at_utc": "2026-01-01T00:00:00Z", "value": 1},
        {"customer_id": "c1", "updated_at_utc": "2026-01-02T00:00:00Z", "value": 2},
    ]
    result = dedupe_records_latest(rows, "customer_id", "updated_at_utc")
    assert len(result) == 1
    assert result[0]["value"] == 2


@pytest.mark.phase_c
def test_dedup_is_stable_for_identical_timestamps():
    rows = [
        {"customer_id": "c1", "updated_at_utc": "2026-01-02T00:00:00Z", "value": "a"},
        {"customer_id": "c1", "updated_at_utc": "2026-01-02T00:00:00Z", "value": "b"},
    ]
    result = dedupe_records_latest(rows, "customer_id", "updated_at_utc")
    assert len(result) == 1
