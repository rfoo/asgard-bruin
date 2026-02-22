import pytest

from asgard.checks import run_checks_fail_fast


@pytest.mark.phase_e
def test_check_runner_fails_fast_on_error():
    executed = []

    def ok_check():
        executed.append("ok")

    def failing_check():
        executed.append("fail")
        raise AssertionError("boom")

    def late_check():
        executed.append("late")

    with pytest.raises(AssertionError):
        run_checks_fail_fast([ok_check, failing_check, late_check])
    assert executed == ["ok", "fail"]


@pytest.mark.phase_e
def test_check_runner_exit_code_zero_on_all_pass():
    run_checks_fail_fast([lambda: None, lambda: None])
