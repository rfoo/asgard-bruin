import pytest

from asgard.config import merge_defaults_env, redact_secrets


@pytest.mark.phase_g
def test_config_loader_merges_defaults_and_env():
    merged = merge_defaults_env({"A": "1", "B": "2"}, {"B": "3"})
    assert merged == {"A": "1", "B": "3"}


@pytest.mark.phase_g
def test_config_loader_never_logs_secret_values():
    assert redact_secrets("api token=abcd") == "[REDACTED_SENSITIVE_OUTPUT]"
