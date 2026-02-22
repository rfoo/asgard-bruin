from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

from .build import build_marts, build_staging, init_duckdb
from .checks import run_standard_checks
from .config import REQUIRED_TOOLS, detect_missing_tools, load_config
from .dates import date_range_inclusive
from .ducklake import (
    build_compaction_command,
    build_snapshot_expiry_command,
    cutover_env_switch,
    cutover_requires_preflight,
    rollback_env_switch,
    validate_extension_version,
)
from .extract import ENTITIES, extract_all_entities, parse_entities_csv
from .metabase_import import format_import_summary, import_electricity_dashboard
from .overwrite import (
    OverwriteSummary,
    execute_curated_overwrite,
    execute_raw_entity_overwrite,
    plan_curated_overwrite,
    plan_raw_entity_overwrite,
)
from .publish import build_publish_plan_atomic, execute_publish_plan_atomic
from .source_adapters import SOURCE_KINDS, resolve_source_adapter


def _run_date_arg(args: argparse.Namespace, cfg: dict[str, str]) -> str:
    return args.run_date or cfg["ASGARD_DEFAULT_RUN_DATE"]


def _print_overwrite_summary(summary: OverwriteSummary, run_date: str, entities: list[str]) -> None:
    print(
        (
            f"[overwrite] mode={summary.mode} run_date={run_date} entities={','.join(entities)} "
            f"confirm={str(summary.confirm).lower()} dry_run={str(summary.dry_run).lower()} "
            f"backup_root={summary.backup_root} timestamp={summary.timestamp} "
            f"targets_total={summary.targets_total} targets_existing={summary.targets_existing} "
            f"moved_targets={summary.moved_targets} skipped_targets={summary.skipped_targets} "
            f"files_total={summary.files_total} bytes_total={summary.bytes_total} "
            f"duration_seconds={summary.duration_seconds:.3f}"
        )
    )


def _build_source_adapter(cfg: dict[str, str], source_kind: str):
    csv_url_map = _csv_source_url_map(cfg)
    return resolve_source_adapter(
        source_kind=source_kind,
        api_base_url=cfg["ASGARD_API_BASE_URL"],
        api_token=cfg["ASGARD_API_TOKEN"],
        api_timeout_seconds=int(cfg["ASGARD_API_TIMEOUT_SECONDS"]),
        api_page_size=int(cfg["ASGARD_API_PAGE_SIZE"]),
        api_max_pages=int(cfg["ASGARD_API_MAX_PAGES"]),
        api_max_retries=int(cfg["ASGARD_API_MAX_RETRIES"]),
        api_backoff_initial_seconds=float(cfg["ASGARD_API_BACKOFF_INITIAL_SECONDS"]),
        api_backoff_factor=float(cfg["ASGARD_API_BACKOFF_FACTOR"]),
        api_backoff_max_seconds=float(cfg["ASGARD_API_BACKOFF_MAX_SECONDS"]),
        api_circuit_failure_threshold=int(cfg["ASGARD_API_CIRCUIT_FAILURE_THRESHOLD"]),
        api_circuit_open_seconds=float(cfg["ASGARD_API_CIRCUIT_OPEN_SECONDS"]),
        api_circuit_half_open_max_requests=int(cfg["ASGARD_API_CIRCUIT_HALF_OPEN_MAX_REQUESTS"]),
        fixtures_root=cfg["ASGARD_FIXTURES_ROOT"],
        csv_root=cfg["ASGARD_CSV_SOURCE_DIR"],
        csv_url_map=csv_url_map,
        tls_ca_bundle_path=cfg["ASGARD_TLS_CA_BUNDLE"],
        tls_insecure_skip_verify=_parse_bool(cfg.get("ASGARD_TLS_INSECURE_SKIP_VERIFY", "false")),
    )


def _csv_source_url_map(cfg: dict[str, str]) -> dict[str, str]:
    raw = cfg.get("ASGARD_CSV_SOURCE_URLS_JSON", "{}").strip()
    if not raw:
        return {}
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("ASGARD_CSV_SOURCE_URLS_JSON must be a JSON object")
    normalized: dict[str, str] = {}
    for key, value in data.items():
        if not isinstance(key, str) or not isinstance(value, str):
            raise ValueError("ASGARD_CSV_SOURCE_URLS_JSON entries must be string:string")
        normalized[key.strip()] = value.strip()
    return normalized


def _parse_bool(value: str) -> bool:
    normalized = value.strip().lower()
    return normalized in {"1", "true", "yes", "on"}


def cmd_doctor(_args: argparse.Namespace) -> int:
    missing = detect_missing_tools(REQUIRED_TOOLS)
    if missing:
        print("Missing required tools:", ", ".join(missing))
        return 1
    print("Doctor check passed")
    return 0


def cmd_init_duckdb(_args: argparse.Namespace) -> int:
    cfg = load_config()
    init_duckdb(cfg["ASGARD_DUCKDB_PATH"])
    print(f"Initialized DuckDB at {cfg['ASGARD_DUCKDB_PATH']}")
    return 0


def cmd_extract(args: argparse.Namespace) -> int:
    cfg = load_config()
    run_date = _run_date_arg(args, cfg)
    source_adapter = _build_source_adapter(cfg, args.source_kind)
    source = source_adapter.source_name
    raw_root = str(Path(cfg["ASGARD_DATA_DIR"]) / "raw")
    allowed_entities = ENTITIES
    if args.source_kind == "csv":
        allowed_entities = ENTITIES + sorted(_csv_source_url_map(cfg).keys())
    entities = parse_entities_csv(args.entities, allowed_entities=allowed_entities)

    if args.overwrite_mode == "entity":
        effective_dry_run = args.dry_run or not args.confirm
        plan = plan_raw_entity_overwrite(raw_root, source=source, entities=entities)
        summary = execute_raw_entity_overwrite(
            plan=plan,
            backup_root=Path(cfg["ASGARD_DATA_DIR"]) / "backups" / "raw",
            source=source,
            confirm=args.confirm,
            dry_run=effective_dry_run,
        )
        _print_overwrite_summary(summary, run_date=run_date, entities=entities)
        if not args.confirm:
            print("Dry-run only. Re-run with --confirm to execute overwrite and extraction.")
            return 0

    results = extract_all_entities(
        data_raw_dir=raw_root,
        run_date=run_date,
        entities=entities,
        source_adapter=source_adapter,
    )
    for result in results:
        print(f"extracted {result.entity}: {result.record_count} -> {result.output_path}")
    if args.source_kind == "api" and hasattr(source_adapter, "observability_summary"):
        print(f"[api-observability] {source_adapter.observability_summary()}")
    return 0


def cmd_staging(args: argparse.Namespace) -> int:
    cfg = load_config()
    run_date = _run_date_arg(args, cfg)
    build_staging(
        db_path=cfg["ASGARD_DUCKDB_PATH"],
        raw_dir=str(Path(cfg["ASGARD_DATA_DIR"]) / "raw"),
        run_date=run_date,
        source=args.source,
    )
    print("Staging build finished")
    return 0


def cmd_marts(_args: argparse.Namespace) -> int:
    cfg = load_config()
    build_marts(cfg["ASGARD_DUCKDB_PATH"])
    print("Mart build finished")
    return 0


def cmd_checks(_args: argparse.Namespace) -> int:
    cfg = load_config()
    run_standard_checks(cfg["ASGARD_DUCKDB_PATH"])
    print("All checks passed")
    return 0


def cmd_all(args: argparse.Namespace) -> int:
    cfg = load_config()
    run_date = _run_date_arg(args, cfg)
    source_adapter = _build_source_adapter(cfg, args.source_kind)
    for command in (
        ["python3", "-m", "asgard.cli", "init-duckdb"],
        ["python3", "-m", "asgard.cli", "extract", "--run-date", run_date, "--source-kind", args.source_kind],
        ["python3", "-m", "asgard.cli", "staging", "--run-date", run_date, "--source", source_adapter.source_name],
        ["python3", "-m", "asgard.cli", "marts"],
        ["python3", "-m", "asgard.cli", "checks"],
    ):
        env = os.environ.copy()
        env["PYTHONPATH"] = f"{Path(__file__).resolve().parents[2]}:{env.get('PYTHONPATH', '')}"
        subprocess.check_call(command, env=env)
    return 0


def cmd_rebuild(args: argparse.Namespace) -> int:
    cfg = load_config()
    run_date = _run_date_arg(args, cfg)
    started = time.perf_counter()

    if args.overwrite_curated:
        effective_dry_run = args.dry_run or not args.confirm
        plan = plan_curated_overwrite(cfg["ASGARD_DUCKDB_PATH"])
        summary = execute_curated_overwrite(
            plan=plan,
            backup_root=Path(cfg["ASGARD_DATA_DIR"]) / "backups" / "curated",
            confirm=args.confirm,
            dry_run=effective_dry_run,
        )
        _print_overwrite_summary(summary, run_date=run_date, entities=["curated.duckdb"])
        if not args.confirm:
            print("Dry-run only. Re-run with --confirm to execute curated overwrite and rebuild.")
            return 0

    init_duckdb(cfg["ASGARD_DUCKDB_PATH"])
    build_staging(
        db_path=cfg["ASGARD_DUCKDB_PATH"],
        raw_dir=str(Path(cfg["ASGARD_DATA_DIR"]) / "raw"),
        run_date=run_date,
        source=args.source,
    )
    build_marts(cfg["ASGARD_DUCKDB_PATH"])
    run_standard_checks(cfg["ASGARD_DUCKDB_PATH"])
    print(
        f"[rebuild] run_date={run_date} overwrite_curated={str(args.overwrite_curated).lower()} "
        f"duration_seconds={time.perf_counter() - started:.3f}"
    )
    return 0


def cmd_backfill(args: argparse.Namespace) -> int:
    cfg = load_config()
    source_adapter = _build_source_adapter(cfg, args.source_kind)
    env = os.environ.copy()
    env["PYTHONPATH"] = f"{Path(__file__).resolve().parents[2]}:{env.get('PYTHONPATH', '')}"
    for day in date_range_inclusive(args.from_date, args.to_date):
        day_text = day.isoformat()
        subprocess.check_call(
            ["python3", "-m", "asgard.cli", "extract", "--run-date", day_text, "--source-kind", args.source_kind],
            env=env,
        )
        subprocess.check_call(
            ["python3", "-m", "asgard.cli", "staging", "--run-date", day_text, "--source", source_adapter.source_name],
            env=env,
        )
    subprocess.check_call(["python3", "-m", "asgard.cli", "marts"], env=env)
    subprocess.check_call(["python3", "-m", "asgard.cli", "checks"], env=env)
    print(f"Backfill finished for {args.from_date}..{args.to_date} using {cfg['ASGARD_STORAGE_MODE']}")
    return 0


def cmd_ducklake_init(_args: argparse.Namespace) -> int:
    cfg = load_config()
    validate_extension_version(cfg["ASGARD_DUCKLAKE_EXTENSION_VERSION"])
    catalog_path = Path(cfg["ASGARD_DUCKLAKE_CATALOG_PATH"])
    data_path = Path(cfg["ASGARD_DUCKLAKE_DATA_PATH"])
    catalog_path.parent.mkdir(parents=True, exist_ok=True)
    data_path.mkdir(parents=True, exist_ok=True)
    if not catalog_path.exists():
        catalog_path.write_text("ducklake_catalog_placeholder=1\n", encoding="utf-8")
    print(f"DuckLake initialized: catalog={catalog_path} data={data_path}")
    return 0


def cmd_ducklake_maintenance(_args: argparse.Namespace) -> int:
    cfg = load_config()
    catalog_path = cfg["ASGARD_DUCKLAKE_CATALOG_PATH"]
    print(build_snapshot_expiry_command(catalog_path))
    print(build_compaction_command(catalog_path))
    return 0


def cmd_publish_serving(args: argparse.Namespace) -> int:
    cfg = load_config()
    source = args.source or cfg["ASGARD_DUCKDB_PATH"]
    target = args.target or cfg["ASGARD_SERVING_DUCKDB_PATH"]
    plan = build_publish_plan_atomic(source, target)
    execute_publish_plan_atomic(plan)
    print(f"Published mart serving db to {target}")
    return 0


def cmd_cutover(_args: argparse.Namespace) -> int:
    cutover_requires_preflight(True)
    updated = cutover_env_switch(load_config())
    print(f"Cutover storage mode -> {updated['ASGARD_STORAGE_MODE']}")
    return 0


def cmd_rollback(_args: argparse.Namespace) -> int:
    updated = rollback_env_switch(load_config())
    print(f"Rollback storage mode -> {updated['ASGARD_STORAGE_MODE']}")
    return 0


def cmd_test_phase(args: argparse.Namespace) -> int:
    if shutil.which("python3") is None:
        print("pytest is not installed")
        return 1
    subprocess.check_call(["python3", "-m", "pytest", "-m", args.phase, "-q"])
    subprocess.check_call(["python3", "-m", "pytest", "tests/unit", "-q"])
    print(f"Phase gate passed: {args.phase}")
    return 0


def cmd_metabase_import_electricity(args: argparse.Namespace) -> int:
    summary = import_electricity_dashboard(
        base_url=args.base_url,
        username=args.username,
        password=args.password,
        database_name=args.database,
        dashboard_name=args.dashboard_name,
        sql_dir=args.sql_dir,
        collection_id=args.collection_id,
        dry_run=args.dry_run,
    )
    print(format_import_summary(summary))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Asgard local stack CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor").set_defaults(func=cmd_doctor)
    sub.add_parser("init-duckdb").set_defaults(func=cmd_init_duckdb)

    extract = sub.add_parser("extract")
    extract.add_argument("--run-date", default="")
    extract.add_argument("--entities", default=",".join(ENTITIES))
    extract.add_argument("--source-kind", choices=SOURCE_KINDS, default="fixture")
    extract.add_argument("--overwrite-mode", choices=["none", "entity"], default="none")
    extract.add_argument("--confirm", action="store_true")
    extract.add_argument("--dry-run", action="store_true")
    extract.set_defaults(func=cmd_extract)

    staging = sub.add_parser("staging")
    staging.add_argument("--run-date", default="")
    staging.add_argument("--source", default="rest")
    staging.set_defaults(func=cmd_staging)

    sub.add_parser("marts").set_defaults(func=cmd_marts)
    sub.add_parser("checks").set_defaults(func=cmd_checks)

    run_all = sub.add_parser("all")
    run_all.add_argument("--run-date", default="")
    run_all.add_argument("--source-kind", choices=SOURCE_KINDS, default="fixture")
    run_all.set_defaults(func=cmd_all)

    rebuild = sub.add_parser("rebuild")
    rebuild.add_argument("--run-date", default="")
    rebuild.add_argument("--source", default="rest")
    rebuild.add_argument("--overwrite-curated", action="store_true")
    rebuild.add_argument("--confirm", action="store_true")
    rebuild.add_argument("--dry-run", action="store_true")
    rebuild.set_defaults(func=cmd_rebuild)

    backfill = sub.add_parser("backfill")
    backfill.add_argument("--from-date", required=True)
    backfill.add_argument("--to-date", required=True)
    backfill.add_argument("--source-kind", choices=SOURCE_KINDS, default="fixture")
    backfill.set_defaults(func=cmd_backfill)

    sub.add_parser("ducklake-init").set_defaults(func=cmd_ducklake_init)
    sub.add_parser("ducklake-maintenance").set_defaults(func=cmd_ducklake_maintenance)

    publish = sub.add_parser("publish-serving")
    publish.add_argument("--source", default="")
    publish.add_argument("--target", default="")
    publish.set_defaults(func=cmd_publish_serving)

    sub.add_parser("ducklake-cutover").set_defaults(func=cmd_cutover)
    sub.add_parser("ducklake-rollback").set_defaults(func=cmd_rollback)

    phase = sub.add_parser("test-phase")
    phase.add_argument("--phase", required=True)
    phase.set_defaults(func=cmd_test_phase)

    metabase_import = sub.add_parser("metabase-import-electricity")
    metabase_import.add_argument("--base-url", default=os.environ.get("METABASE_BASE_URL", "http://localhost:3000"))
    metabase_import.add_argument("--username", default=os.environ.get("METABASE_USERNAME", ""))
    metabase_import.add_argument("--password", default=os.environ.get("METABASE_PASSWORD", ""))
    metabase_import.add_argument("--database", default=os.environ.get("METABASE_DATABASE", "Asgard DuckDB"))
    metabase_import.add_argument("--dashboard-name", default="Swiss Electricity Monthly")
    metabase_import.add_argument("--sql-dir", default="metabase/sql/electricity")
    metabase_import.add_argument("--collection-id", type=int, default=None)
    metabase_import.add_argument("--dry-run", action="store_true")
    metabase_import.set_defaults(func=cmd_metabase_import_electricity)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
