from pathlib import Path

import pytest

from asgard.extract import extract_entity
from asgard.source_adapters import FixtureSourceAdapter


@pytest.mark.phase_b
def test_extract_returns_record_count_and_output_path(tmp_path):
    data_raw_dir = tmp_path / "raw"
    result = extract_entity(
        data_raw_dir=str(data_raw_dir),
        run_date="2026-02-18",
        entity="customers",
        source_adapter=FixtureSourceAdapter(fixtures_root="tests/fixtures/rest"),
    )
    assert result.record_count > 0
    assert result.output_path.endswith(".parquet")
    assert Path(result.output_path).is_relative_to(data_raw_dir)


@pytest.mark.phase_b
def test_append_only_mode_never_overwrites_existing_partition(tmp_path):
    data_raw_dir = tmp_path / "raw"
    extract_entity(
        data_raw_dir=str(data_raw_dir),
        run_date="2026-02-18",
        entity="products",
        source_adapter=FixtureSourceAdapter(fixtures_root="tests/fixtures/rest"),
    )
    with pytest.raises(FileExistsError):
        extract_entity(
            data_raw_dir=str(data_raw_dir),
            run_date="2026-02-18",
            entity="products",
            source_adapter=FixtureSourceAdapter(fixtures_root="tests/fixtures/rest"),
        )
