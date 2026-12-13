\
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["application"] == "SupportIQ"
    assert response.json()["status"] == "running"


def test_health_live_endpoint():
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json()["status"] == "alive"


def test_health_ready_endpoint_reports_runtime_analysis_capability():
    response = client.get("/health/ready")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ready"
    assert body["capabilities"]["metadata"] is True
    assert body["capabilities"]["analysis"] == bool(body["available_models"])
    assert body["analysis_status"] in {"ready", "degraded", "not_configured"}


def test_successful_response_contains_request_id_and_timing():
    response = client.get("/health/live")
    assert response.headers.get("X-Request-ID")
    assert float(response.headers["X-Process-Time-Ms"]) >= 0
