import pytest

from asgard.ducklake import generate_ducklake_check_specs


@pytest.mark.phase_p2_4
def test_ducklake_check_specs_include_fk_and_domain_checks():
    specs = generate_ducklake_check_specs()
    kinds = {spec["type"] for spec in specs}
    assert "fk" in kinds
    assert "domain" in kinds


@pytest.mark.phase_p2_4
def test_ducklake_check_specs_include_uniqueness_and_not_null():
    specs = generate_ducklake_check_specs()
    kinds = {spec["type"] for spec in specs}
    assert "unique" in kinds
    assert "not_null" in kinds
