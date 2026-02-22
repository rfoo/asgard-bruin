from __future__ import annotations

import time
from collections.abc import Callable


def run_checks_fail_fast(checks: list[Callable[[], None]]) -> None:
    for check in checks:
        check()


def _assert_zero(conn, sql: str, error_message: str) -> None:
    value = conn.execute(sql).fetchone()[0]
    if int(value) != 0:
        raise AssertionError(error_message)


def _table_exists(conn, table_fqn: str) -> bool:
    schema, table = table_fqn.split(".", 1)
    count = conn.execute(
        """
        SELECT count(*)
        FROM information_schema.tables
        WHERE table_schema = ? AND table_name = ?
        """,
        [schema, table],
    ).fetchone()[0]
    return int(count) == 1


def build_standard_data_check_specs(
    *,
    include_electricity_monthly: bool,
    include_electricity_mart: bool = False,
    include_electricity_agg: bool = False,
) -> list[tuple[str, str]]:
    specs: list[tuple[str, str]] = [
        (
            """
            SELECT count(*) FROM (
                SELECT order_id, count(*) AS cnt
                FROM stg.stg_orders
                GROUP BY order_id
                HAVING count(*) > 1
            )
            """,
            "stg.stg_orders order_id must be unique",
        ),
        (
            "SELECT count(*) FROM mart.fct_orders WHERE customer_key IS NULL",
            "mart.fct_orders.customer_key must not be null",
        ),
        (
            """
            SELECT count(*)
            FROM mart.fct_order_items fi
            LEFT JOIN mart.dim_product dp ON fi.product_key = dp.product_key
            WHERE fi.product_key IS NOT NULL AND dp.product_key IS NULL
            """,
            "fct_order_items -> dim_product reference broken",
        ),
        (
            """
            SELECT count(*)
            FROM stg.stg_orders
            WHERE order_status NOT IN ('paid', 'cancelled', 'refunded', 'pending', 'unknown')
            """,
            "stg.stg_orders.order_status outside allowed domain",
        ),
        (
            "SELECT count(*) FROM mart.fct_order_items WHERE quantity < 0 OR line_total_net < 0",
            "mart.fct_order_items has invalid negative values",
        ),
        (
            """
            SELECT count(*)
            FROM mart.fct_orders fo
            LEFT JOIN mart.dim_date dd ON fo.order_date_id = dd.date_id
            WHERE fo.order_date_id IS NOT NULL AND dd.date_id IS NULL
            """,
            "mart.fct_orders.order_date_id -> mart.dim_date.date_id reference broken",
        ),
        (
            """
            SELECT count(*)
            FROM mart.fct_order_items fi
            LEFT JOIN mart.dim_date dd ON fi.order_date_id = dd.date_id
            WHERE fi.order_date_id IS NOT NULL AND dd.date_id IS NULL
            """,
            "mart.fct_order_items.order_date_id -> mart.dim_date.date_id reference broken",
        ),
    ]
    if include_electricity_monthly:
        specs.extend(
            [
                (
                    """
                    SELECT count(*) FROM (
                        SELECT year, month, count(*) AS cnt
                        FROM stg.stg_ch_electricity_balance_monthly
                        GROUP BY year, month
                        HAVING count(*) > 1
                    )
                    """,
                    "stg.stg_ch_electricity_balance_monthly grain must be unique per (year, month)",
                ),
                (
                    """
                    SELECT count(*)
                    FROM stg.stg_ch_electricity_balance_monthly
                    WHERE year IS NULL OR month IS NULL OR month_date_id IS NULL
                    """,
                    "stg.stg_ch_electricity_balance_monthly core keys must not be null",
                ),
                (
                    """
                    SELECT count(*)
                    FROM stg.stg_ch_electricity_balance_monthly
                    WHERE month < 1 OR month > 12
                    """,
                    "stg.stg_ch_electricity_balance_monthly.month outside domain 1..12",
                ),
                (
                    """
                    SELECT count(*)
                    FROM stg.stg_ch_electricity_balance_monthly
                    WHERE
                        COALESCE(national_generation_gwh, 0) < 0
                        OR COALESCE(imports_gwh, 0) < 0
                        OR COALESCE(exports_gwh, 0) < 0
                        OR COALESCE(final_consumption_gwh, 0) < 0
                    """,
                    "stg.stg_ch_electricity_balance_monthly has invalid negative energy measures",
                ),
            ]
        )
    if include_electricity_mart:
        specs.extend(
            [
                (
                    """
                    SELECT count(*) FROM (
                        SELECT month_date_id, count(*) AS cnt
                        FROM mart.fct_ch_electricity_balance_monthly
                        GROUP BY month_date_id
                        HAVING count(*) > 1
                    )
                    """,
                    "mart.fct_ch_electricity_balance_monthly grain must be unique per month_date_id",
                ),
                (
                    """
                    SELECT count(*)
                    FROM mart.fct_ch_electricity_balance_monthly
                    WHERE
                        electricity_balance_month_key IS NULL
                        OR month_date_id IS NULL
                        OR year IS NULL
                        OR month IS NULL
                        OR is_definitive IS NULL
                    """,
                    "mart.fct_ch_electricity_balance_monthly core fields must not be null",
                ),
                (
                    """
                    SELECT count(*)
                    FROM mart.fct_ch_electricity_balance_monthly f
                    LEFT JOIN mart.dim_date dd ON f.month_date_id = dd.date_id
                    WHERE f.month_date_id IS NOT NULL AND dd.date_id IS NULL
                    """,
                    "mart.fct_ch_electricity_balance_monthly.month_date_id -> mart.dim_date.date_id reference broken",
                ),
            ]
        )
    if include_electricity_agg:
        specs.extend(
            [
                (
                    """
                    SELECT count(*) FROM (
                        SELECT month_date_id, count(*) AS cnt
                        FROM mart.agg_ch_electricity_monthly
                        GROUP BY month_date_id
                        HAVING count(*) > 1
                    )
                    """,
                    "mart.agg_ch_electricity_monthly grain must be unique per month_date_id",
                ),
                (
                    """
                    SELECT count(*)
                    FROM mart.agg_ch_electricity_monthly
                    WHERE
                        month_date_id IS NULL
                        OR year IS NULL
                        OR month IS NULL
                        OR is_definitive IS NULL
                    """,
                    "mart.agg_ch_electricity_monthly core fields must not be null",
                ),
                (
                    """
                    SELECT count(*)
                    FROM mart.agg_ch_electricity_monthly a
                    LEFT JOIN mart.dim_date dd ON a.month_date_id = dd.date_id
                    WHERE a.month_date_id IS NOT NULL AND dd.date_id IS NULL
                    """,
                    "mart.agg_ch_electricity_monthly.month_date_id -> mart.dim_date.date_id reference broken",
                ),
            ]
        )
    return specs


def run_standard_checks(db_path: str) -> None:
    try:
        import duckdb  # type: ignore
    except ModuleNotFoundError as exc:
        raise RuntimeError("duckdb package is required for SQL/data checks") from exc

    started = time.perf_counter()
    conn = duckdb.connect(db_path)
    try:
        include_electricity_monthly = _table_exists(conn, "stg.stg_ch_electricity_balance_monthly")
        include_electricity_mart = _table_exists(conn, "mart.fct_ch_electricity_balance_monthly")
        include_electricity_agg = _table_exists(conn, "mart.agg_ch_electricity_monthly")
        check_specs = build_standard_data_check_specs(
            include_electricity_monthly=include_electricity_monthly,
            include_electricity_mart=include_electricity_mart,
            include_electricity_agg=include_electricity_agg,
        )
        print(
            "[checks:start] "
            f"db_path={db_path} checks_total={len(check_specs)} "
            f"include_electricity_monthly={str(include_electricity_monthly).lower()} "
            f"include_electricity_mart={str(include_electricity_mart).lower()} "
            f"include_electricity_agg={str(include_electricity_agg).lower()}"
        )
        checks = [
            lambda sql=sql, error_message=error_message: _assert_zero(conn, sql, error_message)
            for sql, error_message in check_specs
        ]
        run_checks_fail_fast(checks)
        print(f"[checks:end] db_path={db_path} duration_seconds={time.perf_counter() - started:.3f}")
    finally:
        conn.close()
