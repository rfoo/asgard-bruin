import socket
import ssl
from urllib.error import HTTPError, URLError

import pytest

from asgard.source_adapters import (
    ApiSourceAdapter,
    CsvSourceAdapter,
    FixtureSourceAdapter,
    build_ssl_context,
    resolve_source_adapter,
)


@pytest.mark.phase_b
def test_fixture_source_adapter_reads_json_fixture():
    adapter = FixtureSourceAdapter(fixtures_root="tests/fixtures/rest")
    rows = adapter.fetch_records("customers", "2026-02-18")
    assert len(rows) >= 1
    assert "customer_id" in rows[0]


@pytest.mark.phase_b
def test_csv_source_adapter_reads_csv_rows(tmp_path):
    csv_root = tmp_path / "csv"
    csv_root.mkdir(parents=True)
    csv_file = csv_root / "customers.csv"
    csv_file.write_text("customer_id,email\nc-1,a@example.com\n", encoding="utf-8")

    adapter = CsvSourceAdapter(csv_root=str(csv_root))
    rows = adapter.fetch_records("customers", "2026-02-18")
    assert rows == [{"customer_id": "c-1", "email": "a@example.com"}]


@pytest.mark.phase_b
def test_resolve_source_adapter_for_csv_has_csv_source_name():
    adapter = resolve_source_adapter(
        source_kind="csv",
        api_base_url="",
        api_token="",
        api_timeout_seconds=30,
        api_page_size=500,
        api_max_pages=100,
        api_max_retries=3,
        api_backoff_initial_seconds=0.5,
        api_backoff_factor=2.0,
        api_backoff_max_seconds=8.0,
        api_circuit_failure_threshold=5,
        api_circuit_open_seconds=30.0,
        api_circuit_half_open_max_requests=1,
        fixtures_root="tests/fixtures/rest",
        csv_root="tests/fixtures/csv",
        csv_url_map={},
        tls_ca_bundle_path="",
        tls_insecure_skip_verify=False,
    )
    assert adapter.source_name == "csv"


@pytest.mark.phase_b
def test_csv_source_adapter_missing_file_raises(tmp_path):
    adapter = CsvSourceAdapter(csv_root=str(tmp_path / "missing"))
    with pytest.raises(FileNotFoundError):
        adapter.fetch_records("orders", "2026-02-18")


@pytest.mark.phase_b
def test_csv_source_adapter_loads_remote_url(monkeypatch):
    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            del exc_type, exc, tb
            return False

        def read(self):
            return "col_a;col_b\nx;1\n".encode("utf-8")

    monkeypatch.setattr("asgard.source_adapters.urlopen", lambda request, timeout, context=None: FakeResponse())
    entity = "remote_only_entity"
    adapter = CsvSourceAdapter(
        csv_root="tests/fixtures/csv",
        csv_url_map={entity: "https://example.com/file.csv"},
        timeout_seconds=30,
    )
    rows = adapter.fetch_records(entity, "2026-02-18")
    assert rows == [{"col_a": "x", "col_b": "1"}]


@pytest.mark.phase_b
def test_csv_source_adapter_ssl_error_has_actionable_message(monkeypatch):
    ssl_err = ssl.SSLCertVerificationError("unable to get local issuer certificate")
    monkeypatch.setattr(
        "asgard.source_adapters.urlopen",
        lambda request, timeout, context=None: (_ for _ in ()).throw(URLError(ssl_err)),
    )
    entity = "remote_only_entity"
    adapter = CsvSourceAdapter(
        csv_root="tests/fixtures/csv",
        csv_url_map={entity: "https://example.com/file.csv"},
        timeout_seconds=30,
    )
    with pytest.raises(RuntimeError, match="ASGARD_TLS_CA_BUNDLE"):
        adapter.fetch_records(entity, "2026-02-18")


@pytest.mark.phase_b
def test_build_ssl_context_insecure_sets_cert_none():
    context = build_ssl_context(ca_bundle_path="", insecure_skip_verify=True)
    assert context is not None
    assert context.verify_mode == ssl.CERT_NONE


@pytest.mark.phase_b
def test_api_source_adapter_retries_on_429(monkeypatch):
    calls = {"n": 0}
    sleeps = []

    def fake_request(self, url):
        del self, url
        calls["n"] += 1
        if calls["n"] == 1:
            raise HTTPError("http://example/orders", 429, "rate limited", {"Retry-After": "0.01"}, None)
        return {"items": [{"order_id": "o-1"}]}

    monkeypatch.setattr(ApiSourceAdapter, "_request_json", fake_request)
    monkeypatch.setattr(ApiSourceAdapter, "_sleep", lambda self, seconds: sleeps.append(seconds))

    adapter = ApiSourceAdapter(
        base_url="http://example",
        token="",
        timeout_seconds=10,
        fixtures_root="tests/fixtures/rest",
        max_retries=3,
    )
    rows = adapter.fetch_records("orders", "2026-02-18")
    assert rows == [{"order_id": "o-1"}]
    assert calls["n"] == 2
    assert len(sleeps) == 1
    assert adapter.observability.http_429_total == 1
    assert adapter.observability.retries_total == 1


@pytest.mark.phase_b
def test_api_source_adapter_paginates_until_last_page(monkeypatch):
    requested_urls = []

    def fake_request(self, url):
        del self
        requested_urls.append(url)
        if "page=1" in url:
            return {"items": [{"order_id": "o-1"}], "next_page": 2}
        return {"items": [{"order_id": "o-2"}]}

    monkeypatch.setattr(ApiSourceAdapter, "_request_json", fake_request)

    adapter = ApiSourceAdapter(
        base_url="http://example",
        token="",
        timeout_seconds=10,
        fixtures_root="tests/fixtures/rest",
        page_size=200,
        max_pages=10,
    )
    rows = adapter.fetch_records("orders", "2026-02-18")
    assert rows == [{"order_id": "o-1"}, {"order_id": "o-2"}]
    assert any("page_size=200" in url for url in requested_urls)


@pytest.mark.phase_b
def test_api_source_adapter_opens_circuit_after_threshold(monkeypatch):
    calls = {"n": 0}

    def fake_request(self, url):
        del self, url
        calls["n"] += 1
        raise HTTPError("http://example/orders", 503, "down", {}, None)

    monkeypatch.setattr(ApiSourceAdapter, "_request_json", fake_request)
    monkeypatch.setattr(ApiSourceAdapter, "_sleep", lambda self, seconds: None)

    adapter = ApiSourceAdapter(
        base_url="http://example",
        token="",
        timeout_seconds=10,
        fixtures_root="tests/fixtures/rest",
        max_retries=0,
        circuit_failure_threshold=2,
        circuit_open_seconds=60.0,
    )

    with pytest.raises(HTTPError):
        adapter.fetch_records("orders", "2026-02-18")
    with pytest.raises(HTTPError):
        adapter.fetch_records("orders", "2026-02-18")
    with pytest.raises(RuntimeError, match="circuit breaker is open"):
        adapter.fetch_records("orders", "2026-02-18")

    assert calls["n"] == 2
    assert adapter.observability.circuit_open_events >= 1
    assert adapter.observability.circuit_short_circuits >= 1


@pytest.mark.phase_b
def test_api_source_adapter_tracks_timeout_observability(monkeypatch):
    calls = {"n": 0}

    def fake_request(self, url):
        del self, url
        calls["n"] += 1
        if calls["n"] == 1:
            raise URLError(socket.timeout("timed out"))
        return {"items": [{"order_id": "o-1"}]}

    monkeypatch.setattr(ApiSourceAdapter, "_request_json", fake_request)
    monkeypatch.setattr(ApiSourceAdapter, "_sleep", lambda self, seconds: None)

    adapter = ApiSourceAdapter(
        base_url="http://example",
        token="",
        timeout_seconds=10,
        fixtures_root="tests/fixtures/rest",
        max_retries=2,
    )
    rows = adapter.fetch_records("orders", "2026-02-18")
    assert rows == [{"order_id": "o-1"}]
    assert adapter.observability.timeouts_total == 1
    assert adapter.observability.retries_total == 1
    assert "requests_total=" in adapter.observability_summary()
