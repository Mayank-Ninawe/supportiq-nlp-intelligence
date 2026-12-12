from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_taxonomy_is_explicitly_pending_dataset_audit():
    response = client.get("/api/v1/taxonomy")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "pending_dataset_audit"
    assert body["intents"] == []
    assert body["issue_categories"] == []
    assert body["priority_levels"] == ["P1", "P2", "P3", "P4"]


def test_examples_endpoint_does_not_publish_unverified_examples():
    response = client.get("/api/v1/examples")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "pending_curated_examples"
    assert body["examples"] == []


def test_model_info_reports_models_not_trained():
    response = client.get("/api/v1/model-info")

    assert response.status_code == 200
    body = response.json()
    assert body["inference_enabled"] is False
    assert [model["id"] for model in body["models"]] == ["tfidf", "distilbert"]
    assert all(model["status"] == "not_trained" for model in body["models"])
    assert all(model["available"] is False for model in body["models"])


def test_metrics_endpoint_does_not_invent_scores():
    response = client.get("/api/v1/metrics")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "not_evaluated"
    assert body["models"] == []


def test_valid_analysis_request_returns_typed_503_until_model_is_registered():
    response = client.post(
        "/api/v1/analyze",
        json={
            "text": "I was charged twice for my order and one payment is still pending.",
            "model": "both",
        },
    )

    assert response.status_code == 503
    body = response.json()
    assert body["error"]["code"] == "ANALYSIS_PIPELINE_UNAVAILABLE"
    assert body["error"]["request_id"]
    assert response.headers.get("X-Request-ID") == body["error"]["request_id"]


def test_analysis_rejects_message_shorter_than_12_characters():
    response = client.post(
        "/api/v1/analyze",
        json={"text": "Too short", "model": "tfidf"},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_analysis_rejects_message_over_5000_characters():
    response = client.post(
        "/api/v1/analyze",
        json={"text": "x" * 5001, "model": "tfidf"},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_analysis_rejects_unknown_model_value():
    response = client.post(
        "/api/v1/analyze",
        json={
            "text": "I need help with my customer-support account.",
            "model": "some-new-model",
        },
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
        json={
            "text": "I need help with my customer-support account.",
            "model": "tfidf",
            "unexpected": "not allowed",
        },
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_validation_error_does_not_echo_customer_message():
    private_text = "PRIVATE customer account details should never be echoed."
    response = client.post(
        "/api/v1/analyze",
        json={"text": private_text, "model": "unsupported-model"},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert private_text not in response.text


def test_cors_allows_local_nextjs_frontend():
    response = client.options(
        "/api/v1/taxonomy",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"
