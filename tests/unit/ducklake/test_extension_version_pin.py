import pytest

from asgard.ducklake import validate_extension_version


@pytest.mark.phase_p2_1
def test_extension_version_must_be_explicit_not_latest():
    with pytest.raises(ValueError):
        validate_extension_version("latest")


@pytest.mark.phase_p2_1
def test_init_fails_when_version_missing():
    with pytest.raises(ValueError):
        validate_extension_version("")
