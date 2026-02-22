from pathlib import Path

import pytest

from asgard.metabase_import import (
    card_payload,
    dashboard_card_payload,
    default_electricity_card_specs,
    extract_items,
    format_import_summary,
    import_electricity_dashboard,
)


@pytest.mark.phase_f
def test_default_electricity_card_specs_have_expected_names_and_layout():
    specs = default_electricity_card_specs(Path("metabase/sql/electricity"))
    assert [spec.name for spec in specs] == [
        "KPI Trend: Net Imports vs Self-Sufficiency",
        "KPI Trend: Consumption YoY",
        "Balance Check: Generation + Net Imports vs Consumption",
        "Generation Mix (Monthly)",
    ]
    assert specs[0].row == 0 and specs[0].col == 0
    assert specs[1].row == 0 and specs[1].col == 12
    assert specs[2].row == 8 and specs[2].col == 0
    assert specs[3].row == 16 and specs[3].col == 0


@pytest.mark.phase_f
def test_card_payload_uses_native_query_and_database_id():
    payload = card_payload(
        name="My Card",
        sql="select 1",
        database_id=7,
        display="line",
        collection_id=9,
    )
    assert payload["name"] == "My Card"
    assert payload["display"] == "line"
    assert payload["collection_id"] == 9
    assert payload["dataset_query"]["type"] == "native"
    assert payload["dataset_query"]["database"] == 7
    assert payload["dataset_query"]["native"]["query"] == "select 1"


@pytest.mark.phase_f
def test_dashboard_card_payload_contains_layout_fields():
    payload = dashboard_card_payload(card_id=15, row=8, col=0, size_x=24, size_y=8)
    assert payload == {
        "cardId": 15,
        "row": 8,
        "col": 0,
        "sizeX": 24,
        "sizeY": 8,
        "parameter_mappings": [],
    }


@pytest.mark.phase_f
def test_extract_items_supports_list_and_data_wrapped_payload():
    assert extract_items([{"id": 1}, {"id": 2}]) == [{"id": 1}, {"id": 2}]
    assert extract_items({"data": [{"id": 3}]}) == [{"id": 3}]
    assert extract_items({"unexpected": []}) == []


@pytest.mark.phase_f
def test_import_electricity_dashboard_dry_run_returns_plan(tmp_path):
    sql_dir = tmp_path / "sql"
    sql_dir.mkdir(parents=True)
    expected_files = [
        "card_01_kpi_trend.sql",
        "card_02_consumption_yoy.sql",
        "card_03_supply_balance_gap.sql",
        "card_04_generation_mix.sql",
    ]
    for filename in expected_files:
        (sql_dir / filename).write_text("select 1", encoding="utf-8")

    summary = import_electricity_dashboard(
        base_url="http://localhost:3000",
        username="",
        password="",
        database_name="Asgard DuckDB",
        dashboard_name="Swiss Electricity Monthly",
        sql_dir=str(sql_dir),
        collection_id=None,
        dry_run=True,
    )
    assert summary.cards_total == 4


@pytest.mark.phase_f
def test_format_import_summary_contains_core_fields():
    text = format_import_summary(
        import_electricity_dashboard(
            base_url="http://localhost:3000",
            username="",
            password="",
            database_name="Asgard DuckDB",
            dashboard_name="Swiss Electricity Monthly",
            sql_dir="metabase/sql/electricity",
            collection_id=None,
            dry_run=True,
        )
    )
    assert "[metabase-import]" in text
    assert "cards_total=4" in text
    assert "dry_run=true" in text
