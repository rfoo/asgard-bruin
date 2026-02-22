from __future__ import annotations

import csv
import io
import json
import socket
import ssl
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

SOURCE_KINDS = ["fixture", "api", "csv"]


class SourceAdapter(Protocol):
    source_name: str

    def fetch_records(self, entity: str, run_date: str) -> list[dict[str, object]]: ...


def build_ssl_context(*, ca_bundle_path: str, insecure_skip_verify: bool) -> ssl.SSLContext | None:
    if insecure_skip_verify:
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        return context

    bundle = ca_bundle_path.strip()
    if not bundle:
        return None
    bundle_path = Path(bundle)
    if not bundle_path.exists():
        raise FileNotFoundError(f"TLS CA bundle not found: {bundle_path}")
    return ssl.create_default_context(cafile=str(bundle_path))


def _load_json_records(path: Path, entity: str) -> list[dict[str, object]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise ValueError(f"payload for {entity} must be a list")
    return payload


@dataclass(frozen=True)
class FixtureSourceAdapter:
    fixtures_root: str
    source_name: str = "rest"

    def fetch_records(self, entity: str, run_date: str) -> list[dict[str, object]]:
        del run_date
        fixture_path = Path(self.fixtures_root) / f"{entity}.json"
        return _load_json_records(fixture_path, entity)


@dataclass
class ApiObservability:
    requests_total: int = 0
    retries_total: int = 0
    timeouts_total: int = 0
    http_429_total: int = 0
    http_5xx_total: int = 0
    http_4xx_total: int = 0
    failures_total: int = 0
    success_total: int = 0
    circuit_open_events: int = 0
    circuit_short_circuits: int = 0
    breaker_state_changes: int = 0
    total_latency_seconds: float = 0.0
    last_error: str = ""

    def to_log_string(self) -> str:
        avg_latency_ms = 0.0
        if self.requests_total:
            avg_latency_ms = (self.total_latency_seconds / self.requests_total) * 1000.0
        return (
            f"requests_total={self.requests_total} retries_total={self.retries_total} "
            f"timeouts_total={self.timeouts_total} http_429_total={self.http_429_total} "
            f"http_5xx_total={self.http_5xx_total} http_4xx_total={self.http_4xx_total} "
            f"failures_total={self.failures_total} success_total={self.success_total} "
            f"circuit_open_events={self.circuit_open_events} "
            f"circuit_short_circuits={self.circuit_short_circuits} "
            f"breaker_state_changes={self.breaker_state_changes} "
            f"avg_latency_ms={avg_latency_ms:.2f} "
            f"last_error={self.last_error or 'none'}"
        )


@dataclass
class ApiSourceAdapter:
    base_url: str
    token: str
    timeout_seconds: int
    fixtures_root: str
    page_size: int = 500
    max_pages: int = 100
    max_retries: int = 3
    backoff_initial_seconds: float = 0.5
    backoff_factor: float = 2.0
    backoff_max_seconds: float = 8.0
    circuit_failure_threshold: int = 5
    circuit_open_seconds: float = 30.0
    circuit_half_open_max_requests: int = 1
    ssl_context: ssl.SSLContext | None = None
    source_name: str = "rest"
    observability: ApiObservability = field(default_factory=ApiObservability, init=False, repr=False)
    _breaker_state: str = field(default="closed", init=False, repr=False)
    _consecutive_failures: int = field(default=0, init=False, repr=False)
    _open_until_monotonic: float = field(default=0.0, init=False, repr=False)
    _half_open_requests: int = field(default=0, init=False, repr=False)

    def _sleep(self, seconds: float) -> None:
        time.sleep(seconds)

    def _monotonic(self) -> float:
        return time.monotonic()

    def _build_page_url(self, entity: str, run_date: str, page: int) -> str:
        query = urlencode({"run_date": run_date, "page": page, "page_size": self.page_size})
        return f"{self.base_url.rstrip('/')}/{entity}?{query}"

    def _request_json(self, url: str) -> object:
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        request = Request(url=url, headers=headers)
        with urlopen(request, timeout=self.timeout_seconds, context=self.ssl_context) as response:
            return json.loads(response.read().decode("utf-8"))

    def observability_summary(self) -> str:
        return self.observability.to_log_string()

    def _set_breaker_state(self, state: str) -> None:
        if self._breaker_state != state:
            self.observability.breaker_state_changes += 1
        self._breaker_state = state

    def _open_circuit(self) -> None:
        self._set_breaker_state("open")
        self._open_until_monotonic = self._monotonic() + self.circuit_open_seconds
        self._half_open_requests = 0
        self.observability.circuit_open_events += 1

    def _before_request_guard(self) -> None:
        now = self._monotonic()
        if self._breaker_state == "open":
            if now < self._open_until_monotonic:
                self.observability.circuit_short_circuits += 1
                raise RuntimeError("circuit breaker is open; skipping request")
            self._set_breaker_state("half_open")
            self._half_open_requests = 0
        if self._breaker_state == "half_open":
            if self._half_open_requests >= self.circuit_half_open_max_requests:
                self.observability.circuit_short_circuits += 1
                raise RuntimeError("circuit breaker half-open probe limit reached")
            self._half_open_requests += 1

    def _on_request_success(self) -> None:
        self._consecutive_failures = 0
        self._half_open_requests = 0
        self._set_breaker_state("closed")
        self.observability.success_total += 1

    def _on_request_failure(self, exc: Exception) -> None:
        self._consecutive_failures += 1
        self.observability.failures_total += 1
        self.observability.last_error = f"{type(exc).__name__}: {exc}"
        if self._breaker_state == "half_open" or self._consecutive_failures >= self.circuit_failure_threshold:
            self._open_circuit()

    @staticmethod
    def _is_timeout_error(exc: Exception) -> bool:
        if isinstance(exc, TimeoutError | socket.timeout):
            return True
        if isinstance(exc, URLError) and isinstance(exc.reason, TimeoutError | socket.timeout):
            return True
        return False

    @staticmethod
    def _is_ssl_verification_error(exc: Exception) -> bool:
        if isinstance(exc, URLError) and isinstance(exc.reason, ssl.SSLCertVerificationError):
            return True
        return False

    def _retry_after_seconds(self, attempt: int, header_value: str | None) -> float:
        if header_value:
            try:
                retry_after = float(header_value)
                if retry_after >= 0:
                    return min(retry_after, self.backoff_max_seconds)
            except ValueError:
                pass
        computed = self.backoff_initial_seconds * (self.backoff_factor**attempt)
        return min(computed, self.backoff_max_seconds)

    def _request_with_retry(self, url: str) -> object:
        attempt = 0
        while True:
            try:
                self._before_request_guard()
                started = self._monotonic()
                self.observability.requests_total += 1
                payload = self._request_json(url)
                self.observability.total_latency_seconds += self._monotonic() - started
                self._on_request_success()
                return payload
            except HTTPError as exc:
                if exc.code == 429:
                    self.observability.http_429_total += 1
                elif 500 <= exc.code <= 599:
                    self.observability.http_5xx_total += 1
                elif 400 <= exc.code <= 499:
                    self.observability.http_4xx_total += 1

                should_retry = exc.code in {408, 429} or 500 <= exc.code <= 599
                if not should_retry or attempt >= self.max_retries:
                    self._on_request_failure(exc)
                    raise
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                self.observability.retries_total += 1
                self._sleep(self._retry_after_seconds(attempt, retry_after))
                attempt += 1
            except URLError as exc:
                if self._is_ssl_verification_error(exc):
                    self._on_request_failure(exc)
                    raise RuntimeError(
                        "SSL certificate verification failed. "
                        "Set ASGARD_TLS_CA_BUNDLE to a valid CA bundle path or "
                        "ASGARD_TLS_INSECURE_SKIP_VERIFY=true for local debugging only."
                    ) from exc
                if self._is_timeout_error(exc):
                    self.observability.timeouts_total += 1
                if attempt >= self.max_retries:
                    self._on_request_failure(exc)
                    raise
                self.observability.retries_total += 1
                self._sleep(self._retry_after_seconds(attempt, None))
                attempt += 1
            except TimeoutError as exc:
                self.observability.timeouts_total += 1
                if attempt >= self.max_retries:
                    self._on_request_failure(exc)
                    raise
                self.observability.retries_total += 1
                self._sleep(self._retry_after_seconds(attempt, None))
                attempt += 1

    def _extract_items_and_next(
        self,
        payload: object,
        current_page: int,
    ) -> tuple[list[dict[str, object]], int | str | None]:
        if isinstance(payload, list):
            return payload, None

        if not isinstance(payload, dict):
            raise ValueError("API payload must be list or dict")

        items = payload.get("items", payload.get("results", payload.get("data", [])))
        if not isinstance(items, list):
            raise ValueError("API payload must include list items/results/data")

        next_page_value = payload.get("next_page")
        if isinstance(next_page_value, int):
            return items, next_page_value
        if isinstance(next_page_value, str) and next_page_value.strip():
            return items, int(next_page_value)

        pagination = payload.get("pagination")
        if isinstance(pagination, dict):
            pg_next = pagination.get("next_page")
            if isinstance(pg_next, int):
                return items, pg_next
            if isinstance(pg_next, str) and pg_next.strip():
                return items, int(pg_next)
            if pagination.get("has_next") is True:
                return items, current_page + 1

        next_url = payload.get("next")
        if isinstance(next_url, str) and next_url.strip():
            return items, next_url
        if payload.get("has_next") is True:
            return items, current_page + 1

        return items, None

    def fetch_records(self, entity: str, run_date: str) -> list[dict[str, object]]:
        if not self.base_url:
            fixture_path = Path(self.fixtures_root) / f"{entity}.json"
            return _load_json_records(fixture_path, entity)

        all_rows: list[dict[str, object]] = []
        visited_urls: set[str] = set()
        current_page = 1
        current_url = self._build_page_url(entity, run_date, current_page)

        for _ in range(self.max_pages):
            if current_url in visited_urls:
                raise RuntimeError(f"pagination loop detected for entity '{entity}'")
            visited_urls.add(current_url)

            payload = self._request_with_retry(current_url)
            rows, next_ref = self._extract_items_and_next(payload, current_page)
            all_rows.extend(rows)

            if next_ref is None:
                return all_rows
            if isinstance(next_ref, str):
                current_url = next_ref
                current_page += 1
                continue

            current_page = next_ref
            current_url = self._build_page_url(entity, run_date, current_page)

        raise RuntimeError(f"pagination exceeded max_pages={self.max_pages} for entity '{entity}'")


@dataclass(frozen=True)
class CsvSourceAdapter:
    csv_root: str
    csv_url_map: dict[str, str] = field(default_factory=dict)
    timeout_seconds: int = 30
    ssl_context: ssl.SSLContext | None = None
    source_name: str = "csv"

    @staticmethod
    def _parse_csv_text(csv_text: str) -> list[dict[str, object]]:
        sample = csv_text[:4096]
        delimiter = ","
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
            delimiter = dialect.delimiter
        except csv.Error:
            delimiter = ","

        handle = io.StringIO(csv_text)
        reader = csv.DictReader(handle, delimiter=delimiter)
        return [dict(row) for row in reader]

    def fetch_records(self, entity: str, run_date: str) -> list[dict[str, object]]:
        del run_date
        csv_path = Path(self.csv_root) / f"{entity}.csv"
        if csv_path.exists():
            csv_text = csv_path.read_text(encoding="utf-8")
            return self._parse_csv_text(csv_text)

        url = self.csv_url_map.get(entity, "").strip()
        if not url:
            raise FileNotFoundError(f"csv source for entity '{entity}' not found: {csv_path}")

        request = Request(url=url, headers={"Accept": "text/csv"})
        try:
            with urlopen(request, timeout=self.timeout_seconds, context=self.ssl_context) as response:
                csv_text = response.read().decode("utf-8-sig")
        except URLError as exc:
            if isinstance(exc.reason, ssl.SSLCertVerificationError):
                raise RuntimeError(
                    "SSL certificate verification failed. "
                    "Set ASGARD_TLS_CA_BUNDLE to a valid CA bundle path or "
                    "ASGARD_TLS_INSECURE_SKIP_VERIFY=true for local debugging only."
                ) from exc
            raise
        return self._parse_csv_text(csv_text)


def resolve_source_adapter(
    *,
    source_kind: str,
    api_base_url: str,
    api_token: str,
    api_timeout_seconds: int,
    api_page_size: int,
    api_max_pages: int,
    api_max_retries: int,
    api_backoff_initial_seconds: float,
    api_backoff_factor: float,
    api_backoff_max_seconds: float,
    api_circuit_failure_threshold: int,
    api_circuit_open_seconds: float,
    api_circuit_half_open_max_requests: int,
    fixtures_root: str,
    csv_root: str,
    csv_url_map: dict[str, str],
    tls_ca_bundle_path: str,
    tls_insecure_skip_verify: bool,
) -> SourceAdapter:
    ssl_context = build_ssl_context(
        ca_bundle_path=tls_ca_bundle_path,
        insecure_skip_verify=tls_insecure_skip_verify,
    )
    if source_kind == "fixture":
        return FixtureSourceAdapter(fixtures_root=fixtures_root)
    if source_kind == "api":
        return ApiSourceAdapter(
            base_url=api_base_url,
            token=api_token,
            timeout_seconds=api_timeout_seconds,
            fixtures_root=fixtures_root,
            page_size=api_page_size,
            max_pages=api_max_pages,
            max_retries=api_max_retries,
            backoff_initial_seconds=api_backoff_initial_seconds,
            backoff_factor=api_backoff_factor,
            backoff_max_seconds=api_backoff_max_seconds,
            circuit_failure_threshold=api_circuit_failure_threshold,
            circuit_open_seconds=api_circuit_open_seconds,
            circuit_half_open_max_requests=api_circuit_half_open_max_requests,
            ssl_context=ssl_context,
        )
    if source_kind == "csv":
        return CsvSourceAdapter(
            csv_root=csv_root,
            csv_url_map=csv_url_map,
            timeout_seconds=api_timeout_seconds,
            ssl_context=ssl_context,
        )
    raise ValueError(f"unsupported source kind: {source_kind}")
