\
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_taxonomy_publishes_phase12_policy_contract():
    response = client.get("/api/v1/taxonomy")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] in {"published", "not_available"}
    assert len(body["issue_categories"]) == 11
    assert body["priority_levels"] == ["P1", "P2", "P3", "P4"]
    assert body["priority_policy_status"] == "implemented_v1"


def test_examples_endpoint_does_not_publish_unverified_examples():
    response = client.get("/api/v1/examples")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "pending_curated_examples"
    assert body["examples"] == []


def test_model_info_reports_real_provider_states():
    response = client.get("/api/v1/model-info")
    assert response.status_code == 200
    body = response.json()
    assert body["inference_enabled"] == any(model["available"] for model in body["models"])
    assert [model["id"] for model in body["models"]] == ["tfidf", "distilbert"]
    assert all(model["status"] in {"not_trained", "trained", "registered", "load_failed"} for model in body["models"])


def test_metrics_endpoint_reports_phase10_provenance_without_winner():
    response = client.get("/api/v1/metrics")
    assert response.status_code == 200
    body = response.json()
    assert body["dataset_scope"] == "synthetic_hybrid"
    assert body["test_rows"] == 2428
    assert body["production_model_selected"] is None


def test_valid_analysis_request_never_fabricates_a_prediction():
    response = client.post(
        "/api/v1/analyze",
        json={
            "text": "I was charged twice for my order and one payment is still pending.",
            "model": "both",
        },
    )
    assert response.status_code in {200, 503}
    if response.status_code == 200:
        assert response.json()["status"] == "success"
        assert set(response.json()["model_results"]) == {"tfidf", "distilbert"}
    else:
        assert response.json()["error"]["code"] == "MODEL_NOT_AVAILABLE"


def test_analysis_rejects_message_shorter_than_12_characters():
    response = client.post("/api/v1/analyze", json={"text": "Too short", "model": "tfidf"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_analysis_rejects_message_over_5000_characters():
    response = client.post("/api/v1/analyze", json={"text": "x" * 5001, "model": "tfidf"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_analysis_rejects_message_with_unknown_model():
    response = client.post(
        "/api/v1/analyze",
        json={"text": "I need help with my customer-support account.", "model": "some-new-model"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_decision_model_is_only_allowed_for_both_mode():
    response = client.post(
        "/api/v1/analyze",
        json={
            "text": "I need help with my customer-support account.",
            "model": "tfidf",
            "decision_model": "distilbert",
        },
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_extra_request_fields_are_rejected():
    response = client.post(
        "/api/v1/analyze",
        json={"text": "I need help with my customer-support account.", "model": "tfidf", "unexpected": "not allowed"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_validation_error_does_not_echo_customer_message():
    private_text = "PRIVATE customer account details should never be echoed."
    response = client.post("/api/v1/analyze", json={"text": private_text, "model": "unsupported-model"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert private_text not in response.text


def test_cors_allows_local_nextjs_frontend_and_exposes_operational_headers():
    response = client.get("/api/v1/capabilities", headers={"Origin": "http://localhost:3000"})
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"
    exposed = response.headers.get("access-control-expose-headers", "").lower()
    assert "x-request-id" in exposed
    assert "x-process-time-ms" in exposed
