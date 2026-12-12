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


def test_health_ready_endpoint_reports_analysis_not_configured():
    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    assert response.json()["capabilities"]["metadata"] is True
    assert response.json()["capabilities"]["analysis"] is False


def test_successful_response_contains_request_id():
    response = client.get("/health/live")

    assert response.headers.get("X-Request-ID")
