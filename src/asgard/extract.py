from __future__ import annotations

import json
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .dates import parse_run_date
from .paths import build_partition_path, ensure_append_only
from .source_adapters import SourceAdapter

ENTITIES = ["customers", "products", "orders", "order_items"]


@dataclass(frozen=True)
class ExtractResult:
    entity: str
    record_count: int
    output_path: str


def _write_records_to_parquet(records: list[dict[str, object]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        import duckdb  # type: ignore
    except ModuleNotFoundError:
        # Fallback for environments without duckdb package: keep deterministic artifact path.
        output_path.write_text(
            "\n".join(json.dumps(row, sort_keys=True, ensure_ascii=True) for row in records),
            encoding="utf-8",
        )
        return

    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as tmp:
        temp_path = Path(tmp.name)
        for row in records:
            tmp.write(json.dumps(row) + "\n")
    conn = duckdb.connect()
    try:
        conn.execute("CREATE TABLE _tmp_extract AS SELECT * FROM read_json_auto(?)", [str(temp_path)])
        conn.execute("COPY _tmp_extract TO ? (FORMAT PARQUET)", [str(output_path)])
    finally:
        conn.close()
        temp_path.unlink(missing_ok=True)


def extract_entity(
    *,
    data_raw_dir: str,
    run_date: str,
    entity: str,
    source_adapter: SourceAdapter,
) -> ExtractResult:
    parse_run_date(run_date)
    partition = build_partition_path(data_raw_dir, source_adapter.source_name, entity, run_date)
    ensure_append_only(partition)
    output_path = partition / f"{entity}__{run_date}.parquet"
    if output_path.exists():
        raise FileExistsError(f"output parquet already exists: {output_path}")
    records = source_adapter.fetch_records(entity, run_date)

    _write_records_to_parquet(records, output_path)
    return ExtractResult(entity=entity, record_count=len(records), output_path=str(output_path))


def extract_all_entities(**kwargs) -> list[ExtractResult]:
    entities = kwargs.pop("entities", None) or ENTITIES
    results = []
    for entity in entities:
        result = extract_entity(entity=entity, **kwargs)
        results.append(result)
    return results


def parse_entities_csv(value: str, allowed_entities: list[str] | None = None) -> list[str]:
    entities = [item.strip() for item in value.split(",") if item.strip()]
    if not entities:
        raise ValueError("entities list must not be empty")
    allowed = allowed_entities or ENTITIES
    unknown = [item for item in entities if item not in allowed]
    if unknown:
        raise ValueError(f"unsupported entities: {', '.join(unknown)}")
    return entities
