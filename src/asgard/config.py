from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Callable

DEFAULTS = {
    "ASGARD_DATA_DIR": "./data",
    "ASGARD_DUCKDB_PATH": "./data/curated.duckdb",
    "ASGARD_SERVING_DUCKDB_PATH": "./data/curated.serving.duckdb",
    "ASGARD_DEFAULT_RUN_DATE": "2026-02-18",
    "ASGARD_TIMEZONE": "UTC",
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
    "ASGARD_CSV_SOURCE_URLS_JSON": '{"ch_electricity_balance_monthly":"https://www.uvek-gis.admin.ch/BFE/ogd/35/ogd35_schweizerische_elektrizitaetsbilanz_monatswerte.csv"}',
    "ASGARD_TLS_CA_BUNDLE": "",
    "ASGARD_TLS_INSECURE_SKIP_VERIFY": "false",
    "ASGARD_STORAGE_MODE": "duckdb_file",
    "ASGARD_DUCKLAKE_CATALOG_PATH": "./data/ducklake/catalog.sqlite",
    "ASGARD_DUCKLAKE_DATA_PATH": "./data/ducklake/data",
    "ASGARD_DUCKLAKE_EXTENSION_VERSION": "0.3.0",
}

REQUIRED_TOOLS = ["python3", "duckdb"]


def _load_env_file(path: str = ".env") -> dict[str, str]:
    env_map: dict[str, str] = {}
    env_path = Path(path)
    if not env_path.exists():
        return env_map
    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        env_map[key.strip()] = value.strip()
    return env_map


def merge_defaults_env(defaults: dict[str, str], env_map: dict[str, str]) -> dict[str, str]:
    merged = defaults.copy()
    merged.update({k: v for k, v in env_map.items() if v is not None})
    return merged


def load_config() -> dict[str, str]:
    env_file_map = _load_env_file()
    live_env = {k: v for k, v in os.environ.items() if k.startswith("ASGARD_")}
    merged = merge_defaults_env(DEFAULTS, env_file_map)
    merged = merge_defaults_env(merged, live_env)
    return merged


def default_paths(data_dir: str) -> dict[str, str]:
    base = Path(data_dir)
    return {
        "raw": str(base / "raw"),
        "duckdb": str(base / "curated.duckdb"),
        "serving_duckdb": str(base / "curated.serving.duckdb"),
    }


def resolve_metabase_db_path(cfg: dict[str, str]) -> str:
    return cfg["ASGARD_DUCKDB_PATH"]


def default_visibility_rules() -> dict[str, list[str]]:
    return {"visible_schemas": ["mart"], "hidden_schemas": ["stg"]}


def build_duckdb_ui_command(db_path: str) -> list[str]:
    if not db_path:
        raise ValueError("db_path must not be empty")
    return ["duckdb", db_path]


def redact_secrets(message: str) -> str:
    lowered = message.lower()
    if "token" in lowered or "password" in lowered or "secret" in lowered:
        return "[REDACTED_SENSITIVE_OUTPUT]"
    return message


def detect_missing_tools(tools: list[str], which_func: Callable[[str], str | None] = shutil.which) -> list[str]:
    return [tool for tool in tools if which_func(tool) is None]
