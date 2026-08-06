import json
import logging

from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.logging import JsonFormatter
from app.core.metrics import reset_metrics
from app.main import app


def test_health_endpoints_exist_at_root_and_api(client: TestClient) -> None:
    for path in ("/health/live", "/api/v1/health/live"):
        response = client.get(path)
        assert response.status_code == 200
        assert response.json()["status"] == "alive"

    for path in ("/health/ready", "/api/v1/health/ready"):
        response = client.get(path)
        assert response.status_code == 200
        assert response.json() == {"status": "ready", "database": "ok"}


def test_readiness_returns_503_when_database_is_unavailable(
    client: TestClient, monkeypatch
) -> None:
    monkeypatch.setattr(
        "app.api.v1.endpoints.health.database_ready", lambda: False
    )

    root_response = client.get("/health/ready")
    api_response = client.get("/api/v1/health/ready")

    assert root_response.status_code == 503
    assert root_response.json() == {
        "status": "not_ready",
        "database": "unavailable",
    }
    assert api_response.status_code == 503


def test_every_response_carries_a_request_id(client: TestClient) -> None:
    response = client.get("/health/live")
    request_id = response.headers["x-request-id"]
    assert len(request_id) == 32

    echoed = client.get(
        "/health/live", headers={"X-Request-ID": "req-abc-12345"}
    )
    assert echoed.headers["x-request-id"] == "req-abc-12345"

    sanitized = client.get(
        "/health/live", headers={"X-Request-ID": "bad id with spaces"}
    )
    assert sanitized.headers["x-request-id"] != "bad id with spaces"
    assert len(sanitized.headers["x-request-id"]) == 32


def test_request_logs_include_the_request_id(
    client: TestClient, caplog
) -> None:
    with caplog.at_level(logging.INFO, logger="produkan.request"):
        response = client.get(
            "/health/live", headers={"X-Request-ID": "log-request-1234"}
        )

    records = [
        record
        for record in caplog.records
        if getattr(record, "event", None) == "http_request"
    ]
    assert records
    assert records[-1].request_id == "log-request-1234"
    assert records[-1].status == response.status_code
    assert response.headers["x-request-id"] == "log-request-1234"


def test_json_formatter_emits_structured_fields() -> None:
    record = logging.LogRecord(
        "produkan.request", logging.INFO, __file__, 1, "HTTP request", None, None
    )
    record.request_id = "abcdef123456"
    record.event = "http_request"
    record.method = "GET"
    record.path = "/health/live"
    record.status = 200
    record.duration_ms = 2.5

    payload = json.loads(JsonFormatter().format(record))

    assert payload["request_id"] == "abcdef123456"
    assert payload["event"] == "http_request"
    assert payload["method"] == "GET"
    assert payload["path"] == "/health/live"
    assert payload["status"] == 200
    assert payload["duration_ms"] == 2.5
    assert payload["level"] == "INFO"


def test_metrics_require_a_token_when_configured(
    client: TestClient, monkeypatch
) -> None:
    reset_metrics()
    client.get("/health/live")
    monkeypatch.setattr(settings, "metrics_token", "metrics-secret")

    unauthorized = client.get("/metrics")
    wrong = client.get("/metrics", headers={"Authorization": "Bearer nope"})
    authorized = client.get(
        "/metrics", headers={"Authorization": "Bearer metrics-secret"}
    )

    assert unauthorized.status_code == 404
    assert wrong.status_code == 404
    assert authorized.status_code == 200
    assert authorized.headers["content-type"].startswith("text/plain")
    body = authorized.text
    assert "produkan_http_requests_total" in body
    assert 'path="/health/live"' in body
    assert 'status="200"' in body
    assert "produkan_http_request_duration_seconds_bucket" in body


def test_metrics_are_hidden_in_production_without_a_token(
    client: TestClient, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "metrics_token", "")

    assert client.get("/metrics").status_code == 404


def test_error_metrics_count_failed_requests(
    client: TestClient, monkeypatch
) -> None:
    reset_metrics()
    monkeypatch.setattr(settings, "metrics_token", "metrics-secret")
    assert client.get("/api/v1/does-not-exist").status_code == 404

    metrics = client.get(
        "/metrics", headers={"Authorization": "Bearer metrics-secret"}
    ).text
    assert "produkan_http_errors_total" in metrics
    assert 'status="404"' in metrics


def test_metrics_gate_keeps_other_root_routes_public(client: TestClient) -> None:
    assert client.get("/").status_code == 200
    assert client.get("/health/live").status_code == 200
