from pathlib import Path

import pytest

from asgard.dates import parse_run_date
from asgard.paths import build_partition_path


@pytest.mark.phase_b
def test_partition_path_builder_uses_dt_format():
    path = build_partition_path("data/raw", "rest", "orders", "2026-02-18")
    assert str(path).endswith(str(Path("data/raw/rest/orders/dt=2026-02-18")))


@pytest.mark.phase_b
def test_invalid_run_date_is_rejected():
    with pytest.raises(ValueError):
        parse_run_date("2026-99-99")
