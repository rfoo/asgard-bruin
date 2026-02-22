import pytest

from asgard.build import normalize_email, normalize_order_status


@pytest.mark.phase_c
def test_order_status_mapping_normalizes_to_allowed_domain():
    assert normalize_order_status("completed") == "paid"
    assert normalize_order_status("canceled") == "cancelled"


@pytest.mark.phase_c
def test_email_normalization_is_lowercase_and_trimmed():
    assert normalize_email("  Alice@Example.com ") == "alice@example.com"
