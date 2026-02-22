import argparse
from pathlib import Path

import pytest

from asgard import cli
from asgard.extract import ExtractResult
from asgard.overwrite import OverwriteSummary


def _base_cfg(tmp_path):
    return {
        "ASGARD_DATA_DIR": str(tmp_path / "data"),
        "ASGARD_DUCKDB_PATH": str(tmp_path / "data" / "curated.duckdb"),
        "ASGARD_SERVING_DUCKDB_PATH": str(tmp_path / "data" / "curated.serving.duckdb"),
        "ASGARD_DEFAULT_RUN_DATE": "2026-02-18",
        "ASGARD_API_BASE_URL": "",
        "ASGARD_API_TOKEN": "",
        "ASGARD_API_TIMEOUT_SECONDS": "30",
        "ASGARD_API_PAGE_SIZE": "500",
        "ASGARD_API_MAX_PAGES": "100",
        "ASGARD_API_MAX_RETRIES": "3",
        "ASGARD_API_BACKOFF_INITIAL_SECONDS": "0.5",
        "ASGARD_API_BACKOFF_FACTOR": "2.0",
        "ASGARD_API_BACKOFF_MAX_SECONDS": "8.0",
        "ASGARD_API_CIRCUIT_FAILURE_THRESHOLD": "5",
        "ASGARD_API_CIRCUIT_OPEN_SECONDS": "30",
        "ASGARD_API_CIRCUIT_HALF_OPEN_MAX_REQUESTS": "1",
        "ASGARD_FIXTURES_ROOT": "tests/fixtures/rest",
        "ASGARD_CSV_SOURCE_DIR": "tests/fixtures/csv",
        "ASGARD_CSV_SOURCE_URLS_JSON": "{}",
        "ASGARD_TLS_CA_BUNDLE": "",
        "ASGARD_TLS_INSECURE_SKIP_VERIFY": "false",
    }


@pytest.mark.phase_g
def test_extract_overwrite_without_confirm_returns_dry_run(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(cli, "load_config", lambda: _base_cfg(tmp_path))
    monkeypatch.setattr(cli, "plan_raw_entity_overwrite", lambda *args, **kwargs: [Path("dummy")])
    monkeypatch.setattr(
        cli,
        "execute_raw_entity_overwrite",
        lambda **kwargs: OverwriteSummary(
            mode="raw_entity",
            confirm=False,
            dry_run=True,
            timestamp="20260220T000000Z",
            backup_root="/tmp/backups",
            targets_total=1,
            targets_existing=1,
            moved_targets=0,
            skipped_targets=0,
            files_total=1,
            bytes_total=1,
            duration_seconds=0.01,
        ),
    )

    def _should_not_run_extract(**kwargs):
        raise AssertionError("extract must not run in dry-run mode")

    monkeypatch.setattr(cli, "extract_all_entities", _should_not_run_extract)

    args = argparse.Namespace(
        run_date="2026-02-18",
        entities="customers",
        source_kind="fixture",
        overwrite_mode="entity",
        confirm=False,
        dry_run=False,
    )

    assert cli.cmd_extract(args) == 0
    output = capsys.readouterr().out
    assert "Dry-run only" in output


@pytest.mark.phase_g
def test_extract_overwrite_with_confirm_calls_extract(monkeypatch, tmp_path):
    called = {"extract": False}
    monkeypatch.setattr(cli, "load_config", lambda: _base_cfg(tmp_path))
    monkeypatch.setattr(cli, "plan_raw_entity_overwrite", lambda *args, **kwargs: [Path("dummy")])
    monkeypatch.setattr(
        cli,
        "execute_raw_entity_overwrite",
        lambda **kwargs: OverwriteSummary(
            mode="raw_entity",
            confirm=True,
            dry_run=False,
            timestamp="20260220T000000Z",
            backup_root="/tmp/backups",
            targets_total=1,
            targets_existing=1,
            moved_targets=1,
            skipped_targets=0,
            files_total=1,
            bytes_total=1,
            duration_seconds=0.01,
        ),
    )

    def _run_extract(**kwargs):
        called["extract"] = True
        return [ExtractResult(entity="customers", record_count=2, output_path="/tmp/out.parquet")]

    monkeypatch.setattr(cli, "extract_all_entities", _run_extract)

    args = argparse.Namespace(
        run_date="2026-02-18",
        entities="customers",
        source_kind="fixture",
        overwrite_mode="entity",
        confirm=True,
        dry_run=False,
    )

    assert cli.cmd_extract(args) == 0
    assert called["extract"] is True


@pytest.mark.phase_g
def test_rebuild_overwrite_without_confirm_returns_dry_run(monkeypatch, tmp_path):
    monkeypatch.setattr(cli, "load_config", lambda: _base_cfg(tmp_path))
    monkeypatch.setattr(cli, "plan_curated_overwrite", lambda *_args, **_kwargs: Path("dummy"))
    monkeypatch.setattr(
        cli,
        "execute_curated_overwrite",
        lambda **kwargs: OverwriteSummary(
            mode="curated",
            confirm=False,
            dry_run=True,
            timestamp="20260220T000000Z",
            backup_root="/tmp/backups",
            targets_total=1,
            targets_existing=1,
            moved_targets=0,
            skipped_targets=0,
            files_total=1,
            bytes_total=1,
            duration_seconds=0.01,
        ),
    )

    monkeypatch.setattr(
        cli,
        "init_duckdb",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("must not run")),
    )

    args = argparse.Namespace(
        run_date="2026-02-18", source="rest", overwrite_curated=True, confirm=False, dry_run=False
    )
    assert cli.cmd_rebuild(args) == 0


@pytest.mark.phase_g
def test_rebuild_overwrite_with_confirm_runs_pipeline(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(cli, "load_config", lambda: _base_cfg(tmp_path))
    monkeypatch.setattr(cli, "plan_curated_overwrite", lambda *_args, **_kwargs: Path("dummy"))
    monkeypatch.setattr(
        cli,
        "execute_curated_overwrite",
        lambda **kwargs: OverwriteSummary(
            mode="curated",
            confirm=True,
            dry_run=False,
            timestamp="20260220T000000Z",
            backup_root="/tmp/backups",
            targets_total=1,
            targets_existing=1,
            moved_targets=1,
            skipped_targets=0,
            files_total=1,
            bytes_total=1,
            duration_seconds=0.01,
        ),
    )

    monkeypatch.setattr(cli, "init_duckdb", lambda *_args, **_kwargs: calls.append("init"))
    monkeypatch.setattr(cli, "build_staging", lambda *_args, **_kwargs: calls.append("staging"))
    monkeypatch.setattr(cli, "build_marts", lambda *_args, **_kwargs: calls.append("marts"))
    monkeypatch.setattr(cli, "run_standard_checks", lambda *_args, **_kwargs: calls.append("checks"))

    args = argparse.Namespace(run_date="2026-02-18", source="rest", overwrite_curated=True, confirm=True, dry_run=False)
    assert cli.cmd_rebuild(args) == 0
    assert calls == ["init", "staging", "marts", "checks"]


@pytest.mark.phase_g
def test_extract_csv_allows_entity_from_url_map(monkeypatch, tmp_path):
    cfg = _base_cfg(tmp_path)
    cfg["ASGARD_CSV_SOURCE_URLS_JSON"] = (
        '{"ch_electricity_balance_monthly":"https://www.uvek-gis.admin.ch/BFE/ogd/35/'
        'ogd35_schweizerische_elektrizitaetsbilanz_monatswerte.csv"}'
    )
    monkeypatch.setattr(cli, "load_config", lambda: cfg)

    class DummyCsvAdapter:
        source_name = "csv"

    monkeypatch.setattr(cli, "_build_source_adapter", lambda _cfg, _kind: DummyCsvAdapter())

    captured = {"entities": None}

    def _run_extract(**kwargs):
        captured["entities"] = kwargs["entities"]
        return [
            ExtractResult(
                entity="ch_electricity_balance_monthly",
                record_count=1,
                output_path="/tmp/ch_electricity_balance_monthly.parquet",
            )
        ]

    monkeypatch.setattr(cli, "extract_all_entities", _run_extract)

    args = argparse.Namespace(
        run_date="2026-02-18",
        entities="ch_electricity_balance_monthly",
        source_kind="csv",
        overwrite_mode="none",
        confirm=False,
        dry_run=False,
    )

    assert cli.cmd_extract(args) == 0
    assert captured["entities"] == ["ch_electricity_balance_monthly"]


@pytest.mark.phase_g
def test_publish_serving_uses_config_defaults(monkeypatch, tmp_path):
    cfg = _base_cfg(tmp_path)
    monkeypatch.setattr(cli, "load_config", lambda: cfg)
    captured = {}

    def _build_publish_plan_atomic(source, target):
        captured["source"] = source
        captured["target"] = target
        return {"source": source, "target": target, "temp_target": f"{target}.tmp"}

    monkeypatch.setattr(cli, "build_publish_plan_atomic", _build_publish_plan_atomic)
    monkeypatch.setattr(cli, "execute_publish_plan_atomic", lambda _plan: True)

    args = argparse.Namespace(source="", target="")
    assert cli.cmd_publish_serving(args) == 0
    assert captured["source"] == cfg["ASGARD_DUCKDB_PATH"]
    assert captured["target"] == cfg["ASGARD_SERVING_DUCKDB_PATH"]
