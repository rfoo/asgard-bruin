import pytest

from asgard.ducklake import default_catalog_path, default_data_path


@pytest.mark.phase_p2_1
def test_ducklake_catalog_path_defaults_under_data():
    assert default_catalog_path("./data") == "./data/ducklake/catalog.sqlite"


@pytest.mark.phase_p2_1
def test_ducklake_data_path_defaults_under_data():
    assert default_data_path("./data") == "./data/ducklake/data"
