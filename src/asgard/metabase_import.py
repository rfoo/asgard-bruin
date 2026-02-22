from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class CardSpec:
    name: str
    sql_path: Path
    display: str
    row: int
    col: int
    size_x: int
    size_y: int


@dataclass(frozen=True)
class ImportSummary:
    dashboard_id: int | None
    cards_total: int
    cards_created: int
    cards_updated: int
    dashboard_cards_added: int
    dry_run: bool


def extract_items(payload: object) -> list[dict[str, object]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        data = payload.get("data")
        if isinstance(data, list):
            return [item for item in data if isinstance(item, dict)]
    return []


def card_payload(
    *,
    name: str,
    sql: str,
    database_id: int,
    display: str,
    collection_id: int | None,
) -> dict[str, object]:
    payload: dict[str, object] = {
        "name": name,
        "dataset_query": {
            "type": "native",
            "native": {"query": sql, "template-tags": {}},
            "database": database_id,
        },
        "display": display,
    }
    if collection_id is not None:
        payload["collection_id"] = collection_id
    return payload


def dashboard_card_payload(*, card_id: int, row: int, col: int, size_x: int, size_y: int) -> dict[str, object]:
    return {
        "cardId": card_id,
        "row": row,
        "col": col,
        "sizeX": size_x,
        "sizeY": size_y,
        "parameter_mappings": [],
    }


def default_electricity_card_specs(sql_dir: Path) -> list[CardSpec]:
    return [
        CardSpec(
            name="KPI Trend: Net Imports vs Self-Sufficiency",
            sql_path=sql_dir / "card_01_kpi_trend.sql",
            display="line",
            row=0,
            col=0,
            size_x=12,
            size_y=8,
        ),
        CardSpec(
            name="KPI Trend: Consumption YoY",
            sql_path=sql_dir / "card_02_consumption_yoy.sql",
            display="line",
            row=0,
            col=12,
            size_x=12,
            size_y=8,
        ),
        CardSpec(
            name="Balance Check: Generation + Net Imports vs Consumption",
            sql_path=sql_dir / "card_03_supply_balance_gap.sql",
            display="line",
            row=8,
            col=0,
            size_x=24,
            size_y=8,
        ),
        CardSpec(
            name="Generation Mix (Monthly)",
            sql_path=sql_dir / "card_04_generation_mix.sql",
            display="area",
            row=16,
            col=0,
            size_x=24,
            size_y=10,
        ),
    ]


class MetabaseClient:
    def __init__(self, *, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.session_id = ""

    def _request_json(self, method: str, path: str, payload: dict[str, object] | None = None) -> object:
        url = f"{self.base_url}{path}"
        headers = {"Content-Type": "application/json"}
        if self.session_id:
            headers["X-Metabase-Session"] = self.session_id
        body = None
        if payload is not None:
            body = json.dumps(payload).encode("utf-8")
        request = Request(url=url, method=method, headers=headers, data=body)
        try:
            with urlopen(request, timeout=30) as response:
                raw = response.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except HTTPError as exc:
            details = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Metabase API {method} {path} failed: {exc.code} {details}") from exc

    def login(self, *, username: str, password: str) -> None:
        payload = self._request_json("POST", "/api/session", {"username": username, "password": password})
        if not isinstance(payload, dict) or not isinstance(payload.get("id"), str) or not payload["id"]:
            raise RuntimeError("Metabase login failed: missing session id")
        self.session_id = payload["id"]

    def list_databases(self) -> list[dict[str, object]]:
        payload = self._request_json("GET", "/api/database")
        return extract_items(payload)

    def resolve_database_id(self, database_name: str) -> int:
        for db in self.list_databases():
            if str(db.get("name", "")).strip() == database_name:
                return int(db["id"])
        available = ", ".join(str(db.get("name", "")) for db in self.list_databases())
        raise RuntimeError(f"Metabase database '{database_name}' not found. Available: {available}")

    def list_cards(self) -> list[dict[str, object]]:
        payload = self._request_json("GET", "/api/card?f=all")
        return extract_items(payload)

    def find_card_id_by_name(self, card_name: str) -> int | None:
        for card in self.list_cards():
            if str(card.get("name", "")).strip() == card_name:
                return int(card["id"])
        return None

    def create_card(self, payload: dict[str, object]) -> int:
        created = self._request_json("POST", "/api/card", payload)
        if not isinstance(created, dict) or "id" not in created:
            raise RuntimeError("Metabase card create failed: missing id")
        return int(created["id"])

    def update_card(self, card_id: int, payload: dict[str, object]) -> int:
        updated = self._request_json("PUT", f"/api/card/{card_id}", payload)
        if not isinstance(updated, dict) or "id" not in updated:
            raise RuntimeError("Metabase card update failed: missing id")
        return int(updated["id"])

    def list_dashboards(self) -> list[dict[str, object]]:
        payload = self._request_json("GET", "/api/dashboard")
        return extract_items(payload)

    def find_dashboard_id_by_name(self, dashboard_name: str) -> int | None:
        for dashboard in self.list_dashboards():
            if str(dashboard.get("name", "")).strip() == dashboard_name:
                return int(dashboard["id"])
        return None

    def create_dashboard(self, *, name: str, description: str, collection_id: int | None) -> int:
        payload: dict[str, object] = {"name": name, "description": description}
        if collection_id is not None:
            payload["collection_id"] = collection_id
        created = self._request_json("POST", "/api/dashboard", payload)
        if not isinstance(created, dict) or "id" not in created:
            raise RuntimeError("Metabase dashboard create failed: missing id")
        return int(created["id"])

    def dashboard_card_ids(self, dashboard_id: int) -> set[int]:
        payload = self._request_json("GET", f"/api/dashboard/{dashboard_id}")
        if not isinstance(payload, dict):
            return set()
        ordered = payload.get("ordered_cards")
        if not isinstance(ordered, list):
            return set()
        card_ids: set[int] = set()
        for item in ordered:
            if not isinstance(item, dict):
                continue
            card = item.get("card")
            if isinstance(card, dict) and "id" in card:
                card_ids.add(int(card["id"]))
        return card_ids

    def add_card_to_dashboard(
        self,
        *,
        dashboard_id: int,
        card_id: int,
        row: int,
        col: int,
        size_x: int,
        size_y: int,
    ) -> None:
        payload = dashboard_card_payload(
            card_id=card_id,
            row=row,
            col=col,
            size_x=size_x,
            size_y=size_y,
        )
        self._request_json("POST", f"/api/dashboard/{dashboard_id}/cards", payload)


def _validate_sql_files(specs: list[CardSpec]) -> None:
    missing = [str(spec.sql_path) for spec in specs if not spec.sql_path.exists()]
    if missing:
        raise FileNotFoundError(f"Missing SQL card files: {', '.join(missing)}")


def import_electricity_dashboard(
    *,
    base_url: str,
    username: str,
    password: str,
    database_name: str,
    dashboard_name: str,
    sql_dir: str,
    collection_id: int | None,
    dry_run: bool,
) -> ImportSummary:
    specs = default_electricity_card_specs(Path(sql_dir))
    _validate_sql_files(specs)
    if dry_run:
        return ImportSummary(
            dashboard_id=None,
            cards_total=len(specs),
            cards_created=0,
            cards_updated=0,
            dashboard_cards_added=0,
            dry_run=True,
        )

    if not username or not password:
        raise ValueError("Metabase username and password are required")

    client = MetabaseClient(base_url=base_url)
    client.login(username=username, password=password)
    database_id = client.resolve_database_id(database_name)

    dashboard_id = client.find_dashboard_id_by_name(dashboard_name)
    if dashboard_id is None:
        dashboard_id = client.create_dashboard(
            name=dashboard_name,
            description="Auto-generated dashboard for Swiss electricity monthly KPIs",
            collection_id=collection_id,
        )

    cards_created = 0
    cards_updated = 0
    resolved_card_ids: list[tuple[int, CardSpec]] = []
    for spec in specs:
        sql_text = spec.sql_path.read_text(encoding="utf-8")
        payload = card_payload(
            name=spec.name,
            sql=sql_text,
            database_id=database_id,
            display=spec.display,
            collection_id=collection_id,
        )
        existing_id = client.find_card_id_by_name(spec.name)
        if existing_id is None:
            card_id = client.create_card(payload)
            cards_created += 1
        else:
            card_id = client.update_card(existing_id, payload)
            cards_updated += 1
        resolved_card_ids.append((card_id, spec))

    existing_dashboard_card_ids = client.dashboard_card_ids(dashboard_id)
    dashboard_cards_added = 0
    for card_id, spec in resolved_card_ids:
        if card_id in existing_dashboard_card_ids:
            continue
        client.add_card_to_dashboard(
            dashboard_id=dashboard_id,
            card_id=card_id,
            row=spec.row,
            col=spec.col,
            size_x=spec.size_x,
            size_y=spec.size_y,
        )
        dashboard_cards_added += 1

    return ImportSummary(
        dashboard_id=dashboard_id,
        cards_total=len(specs),
        cards_created=cards_created,
        cards_updated=cards_updated,
        dashboard_cards_added=dashboard_cards_added,
        dry_run=False,
    )


def format_import_summary(summary: ImportSummary) -> str:
    dashboard_text = "none" if summary.dashboard_id is None else str(summary.dashboard_id)
    return (
        f"[metabase-import] dashboard_id={dashboard_text} cards_total={summary.cards_total} "
        f"cards_created={summary.cards_created} cards_updated={summary.cards_updated} "
        f"dashboard_cards_added={summary.dashboard_cards_added} dry_run={str(summary.dry_run).lower()}"
    )
