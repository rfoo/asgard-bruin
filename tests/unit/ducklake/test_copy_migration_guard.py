import pytest

from asgard.ducklake import guard_copy_migration


@pytest.mark.phase_p2_3
def test_copy_migration_is_explicitly_blocked():
    with pytest.raises(RuntimeError):
        guard_copy_migration()


@pytest.mark.phase_p2_3
def test_guard_error_message_contains_remediation():
    with pytest.raises(RuntimeError) as err:
        guard_copy_migration()
    assert "rebuild from raw" in str(err.value)
