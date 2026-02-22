from __future__ import annotations

import hashlib
import json
import re
import time
from collections import defaultdict
from pathlib import Path

from .dates import parse_run_date

STATUS_MAP = {
    "paid": "paid",
    "completed": "paid",
    "cancelled": "cancelled",
    "canceled": "cancelled",
    "refunded": "refunded",
    "pending": "pending",
}


_STG_MODELS_CORE: list[tuple[str, str, bool]] = [
    ("customers", "stg/stg_customers.sql", True),
    ("products", "stg/stg_products.sql", False),
    ("orders", "stg/stg_orders.sql", True),
    ("order_items", "stg/stg_order_items.sql", False),
]
_STG_MODEL_ELECTRICITY = ("ch_electricity_balance_monthly", "stg/stg_ch_electricity_balance_monthly.sql")

_MART_MODELS_CORE = [
    "mart/dim_date.sql",
    "mart/dim_customer.sql",
    "mart/dim_product.sql",
    "mart/fct_orders.sql",
    "mart/fct_order_items.sql",
    "mart/agg_revenue_daily.sql",
]
_MART_MODELS_ELECTRICITY = [
    "mart/fct_ch_electricity_balance_monthly.sql",
    "mart/agg_ch_electricity_monthly.sql",
]

_TEMPLATE_PATTERN = re.compile(r"{{\s*([a-zA-Z0-9_]+)\s*}}")
_MODEL_PATH_PATTERN = re.compile(r"^(stg|mart)/([a-zA-Z0-9_]+)\.sql$")


def normalize_order_status(raw_status: str) -> str:
    normalized = raw_status.strip().lower()
    return STATUS_MAP.get(normalized, "unknown")


def normalize_email(email: str) -> str:
    return email.strip().lower()


def _stable_row_hash(row: dict[str, object]) -> str:
    payload = json.dumps(row, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def dedupe_records_latest(
    records: list[dict[str, object]],
    key_field: str,
    updated_field: str,
) -> list[dict[str, object]]:
    grouped: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in records:
        grouped[str(row[key_field])].append(row)

    output: list[dict[str, object]] = []
    for _, rows in grouped.items():
        winner = sorted(
            rows,
            key=lambda row: (str(row.get(updated_field, "")), _stable_row_hash(row)),
            reverse=True,
        )[0]
        output.append(winner)
    return output


def build_fct_orders_grain(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    seen: dict[str, dict[str, object]] = {}
    for row in rows:
        seen[str(row["order_id"])] = row
    return list(seen.values())


def compute_agg_revenue_daily(rows: list[dict[str, object]]) -> dict[int, dict[str, float]]:
    daily: dict[int, dict[str, float]] = {}
    for row in rows:
        date_id = int(row["order_date_id"])
        bucket = daily.setdefault(date_id, {"orders_count": 0.0, "revenue_net": 0.0, "revenue_gross": 0.0})
        bucket["orders_count"] += 1.0
        bucket["revenue_net"] += float(row.get("order_total_net", 0.0))
        bucket["revenue_gross"] += float(row.get("order_total_gross", 0.0))
    return daily


def _read_pattern(raw_dir: str, source: str, entity: str, run_date: str) -> str:
    return str(Path(raw_dir) / source / entity / f"dt={run_date}" / "*.parquet")


def _has_parquet_partition(raw_dir: str, source: str, entity: str, run_date: str) -> bool:
    partition_dir = Path(raw_dir) / source / entity / f"dt={run_date}"
    if not partition_dir.exists():
        return False
    return any(partition_dir.glob("*.parquet"))


def _table_exists(conn, schema: str, table: str) -> bool:
    count = conn.execute(
        """
        SELECT count(*)
        FROM information_schema.tables
        WHERE table_schema = ? AND table_name = ?
        """,
        [schema, table],
    ).fetchone()[0]
    return int(count) == 1


def _models_root() -> Path:
    return Path(__file__).resolve().parents[2] / "models"


def _model_path(relative_path: str) -> Path:
    path = _models_root() / relative_path
    if not path.exists():
        raise FileNotFoundError(f"SQL model not found: {path}")
    return path


def _sql_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _render_sql_template(sql_text: str, context: dict[str, str]) -> str:
    def _replace(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in context:
            raise ValueError(f"missing SQL template value: {key}")
        return context[key]

    return _TEMPLATE_PATTERN.sub(_replace, sql_text)


def _target_table_name(relative_path: str) -> str:
    match = _MODEL_PATH_PATTERN.match(relative_path)
    if not match:
        raise ValueError(f"unsupported model path: {relative_path}")
    schema, table = match.groups()
    return f"{schema}.{table}"


def _log_event(event: str, **fields: object) -> None:
    serialized = [f"{key}={fields[key]}" for key in sorted(fields)]
    print(f"[build:{event}] {' '.join(serialized)}")


def _execute_model_sql(conn, relative_path: str, context: dict[str, str] | None = None) -> tuple[str, int, float]:
    started = time.perf_counter()
    sql_text = _model_path(relative_path).read_text(encoding="utf-8")
    rendered = _render_sql_template(sql_text, context or {})
    target_table = _target_table_name(relative_path)
    select_sql = rendered.strip().rstrip(";")
    conn.execute(f"CREATE OR REPLACE TABLE {target_table} AS {select_sql}")
    row_count = int(conn.execute(f"SELECT count(*) FROM {target_table}").fetchone()[0])
    duration = time.perf_counter() - started
    _log_event(
        "model",
        model=relative_path,
        target_table=target_table,
        row_count=row_count,
        duration_seconds=f"{duration:.3f}",
    )
    return target_table, row_count, duration


def _execute_stg_model(
    conn,
    *,
    raw_dir: str,
    source: str,
    entity: str,
    model_relative_path: str,
    include_source_system: bool,
    run_date: str,
) -> tuple[str, int, float]:
    context = {
        "raw_path": _sql_literal(_read_pattern(raw_dir, source, entity, run_date)),
    }
    if include_source_system:
        context["source_system"] = _sql_literal(source)
    return _execute_model_sql(conn, model_relative_path, context)


def _build_stg_core_tables(conn, *, raw_dir: str, source: str, run_date: str) -> list[tuple[str, int, float]]:
    stats: list[tuple[str, int, float]] = []
    for entity, model_relative_path, include_source_system in _STG_MODELS_CORE:
        stats.append(
            _execute_stg_model(
                conn,
                raw_dir=raw_dir,
                source=source,
                entity=entity,
                model_relative_path=model_relative_path,
                include_source_system=include_source_system,
                run_date=run_date,
            )
        )
    return stats


def _build_stg_optional_electricity_table(
    conn,
    *,
    raw_dir: str,
    source: str,
    run_date: str,
) -> list[tuple[str, int, float]]:
    entity, model_relative_path = _STG_MODEL_ELECTRICITY
    target_table = _target_table_name(model_relative_path)
    partition_path = Path(raw_dir) / source / entity / f"dt={run_date}"
    if not _has_parquet_partition(raw_dir, source, entity, run_date):
        if _table_exists(conn, "stg", "stg_ch_electricity_balance_monthly"):
            conn.execute(f"DROP TABLE {target_table}")
            _log_event(
                "model_drop",
                target_table=target_table,
                reason="missing_raw_partition",
                partition=partition_path,
            )
        _log_event(
            "model_skip",
            model=model_relative_path,
            reason="missing_raw_partition",
            partition=partition_path,
        )
        return []
    return [
        _execute_stg_model(
            conn,
            raw_dir=raw_dir,
            source=source,
            entity=entity,
            model_relative_path=model_relative_path,
            include_source_system=True,
            run_date=run_date,
        )
    ]


def _build_mart_core_tables(conn) -> list[tuple[str, int, float]]:
    stats: list[tuple[str, int, float]] = []
    for model_relative_path in _MART_MODELS_CORE:
        stats.append(_execute_model_sql(conn, model_relative_path))
    return stats


def _build_mart_optional_electricity_tables(conn) -> list[tuple[str, int, float]]:
    if not _table_exists(conn, "stg", "stg_ch_electricity_balance_monthly"):
        for model_relative_path in _MART_MODELS_ELECTRICITY:
            target_table = _target_table_name(model_relative_path)
            schema, table = target_table.split(".", 1)
            if _table_exists(conn, schema, table):
                conn.execute(f"DROP TABLE {target_table}")
                _log_event(
                    "model_drop",
                    target_table=target_table,
                    reason="missing_dependency",
                    dependency="stg.stg_ch_electricity_balance_monthly",
                )
        _log_event(
            "model_skip",
            model="mart/fct_ch_electricity_balance_monthly.sql,mart/agg_ch_electricity_monthly.sql",
            reason="missing_dependency",
            dependency="stg.stg_ch_electricity_balance_monthly",
        )
        return []
    stats: list[tuple[str, int, float]] = []
    for model_relative_path in _MART_MODELS_ELECTRICITY:
        stats.append(_execute_model_sql(conn, model_relative_path))
    return stats


def _summarize_build_stats(stats: list[tuple[str, int, float]]) -> tuple[int, float]:
    total_rows = sum(row_count for _table, row_count, _duration in stats)
    total_duration = sum(duration for _table, _row_count, duration in stats)
    return total_rows, total_duration


def _require_duckdb(strict: bool = True):
    try:
        import duckdb  # type: ignore
    except ModuleNotFoundError as exc:
        if not strict:
            return None
        raise RuntimeError("duckdb package is required for database build steps") from exc
    return duckdb


def init_duckdb(db_path: str) -> None:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    duckdb = _require_duckdb(strict=False)
    if duckdb is None:
        Path(db_path).touch(exist_ok=True)
        return
    conn = duckdb.connect(db_path)
    try:
        conn.execute("CREATE SCHEMA IF NOT EXISTS stg;")
        conn.execute("CREATE SCHEMA IF NOT EXISTS mart;")
    finally:
        conn.close()


def build_staging(db_path: str, raw_dir: str, run_date: str, source: str = "rest") -> None:
    started = time.perf_counter()
    parse_run_date(run_date)
    _log_event("staging_start", db_path=db_path, raw_dir=raw_dir, run_date=run_date, source=source)
    duckdb = _require_duckdb()
    conn = duckdb.connect(db_path)
    try:
        conn.execute("CREATE SCHEMA IF NOT EXISTS stg;")
        stats = _build_stg_core_tables(conn, raw_dir=raw_dir, source=source, run_date=run_date)
        stats.extend(_build_stg_optional_electricity_table(conn, raw_dir=raw_dir, source=source, run_date=run_date))
    finally:
        conn.close()
    total_rows, model_duration = _summarize_build_stats(stats)
    _log_event(
        "staging_end",
        db_path=db_path,
        model_count=len(stats),
        row_count_total=total_rows,
        model_duration_seconds=f"{model_duration:.3f}",
        total_duration_seconds=f"{time.perf_counter() - started:.3f}",
    )


def build_marts(db_path: str) -> None:
    started = time.perf_counter()
    _log_event("marts_start", db_path=db_path)
    duckdb = _require_duckdb()
    conn = duckdb.connect(db_path)
    try:
        conn.execute("CREATE SCHEMA IF NOT EXISTS mart;")
        stats = _build_mart_core_tables(conn)
        stats.extend(_build_mart_optional_electricity_tables(conn))
    finally:
        conn.close()
    total_rows, model_duration = _summarize_build_stats(stats)
    _log_event(
        "marts_end",
        db_path=db_path,
        model_count=len(stats),
        row_count_total=total_rows,
        model_duration_seconds=f"{model_duration:.3f}",
        total_duration_seconds=f"{time.perf_counter() - started:.3f}",
    )
