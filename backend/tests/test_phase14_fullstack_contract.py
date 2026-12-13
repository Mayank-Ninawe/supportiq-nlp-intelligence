from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)
SAMPLE_TEXT = (
    "😃 I was charged twice for order ORD-7788 for INR 799, "
    "and my refund is still pending."
)


def _assert_exact_span(text: str, item: dict, text_field: str) -> None:
    start = item["start"]
    end = item["end"]
    assert isinstance(start, int) and isinstance(end, int)
    assert 0 <= start < end <= len(text)
    assert text[start:end] == item[text_field]


def test_capabilities_exposes_integrated_modules_and_real_provider_states():
    response = client.get("/api/v1/capabilities")
    assert response.status_code == 200
    body = response.json()

    assert body["inference_status"] in {"ready", "degraded", "unavailable"}
    module_ids = {item["module_id"] for item in body["modules"]}
    assert {"intent_classification", "information_extraction", "business_intelligence"} <= module_ids
    assert {item["model_id"] for item in body["model_providers"]} == {"tfidf", "distilbert"}
    assert body["production_model_selected"] is None


def test_standalone_extraction_preserves_unicode_codepoint_offsets():
    response = client.post("/api/v1/extract", json={"text": SAMPLE_TEXT})
    assert response.status_code == 200
    body = response.json()

    assert body["offset_unit"] == "unicode_codepoint"
    assert body["result_scope"] == "information_extraction_only"
    for item in body["business_objects"]:
        _assert_exact_span(SAMPLE_TEXT, item, "matched_text")
    for item in body["slots"]:
        _assert_exact_span(SAMPLE_TEXT, item, "text")
    for item in body["signals"]:
        _assert_exact_span(SAMPLE_TEXT, item, "matched_text")


def test_full_decision_endpoint_integrates_models_extraction_and_policy():
    response = client.post(
        "/api/v1/decide",
        json={"text": SAMPLE_TEXT, "model": "both"},
    )
    assert response.status_code == 200
    body = response.json()

    assert body["status"] == "success"
    assert body["result_scope"] == "business_intelligence_decision"
    assert body["request_id"] == response.headers["X-Request-ID"]
    assert {"tfidf", "distilbert"} == set(body["model_results"])
    assert body["model_agreement"] in {"agreement", "disagreement"}
    assert body["priority"] in {"P1", "P2", "P3", "P4"}
    assert isinstance(body["needs_review"], bool)
    assert body["decision_status"] in {"classified", "needs_review", "unresolved"}

    extraction = body["extraction"]
    for item in extraction["business_objects"]:
        _assert_exact_span(SAMPLE_TEXT, item, "matched_text")
    for item in extraction["slots"]:
        _assert_exact_span(SAMPLE_TEXT, item, "text")
    for item in extraction["signals"]:
        _assert_exact_span(SAMPLE_TEXT, item, "matched_text")
    for item in body["signal_assessments"]:
        _assert_exact_span(SAMPLE_TEXT, item, "matched_text")

    assert extraction["counts"]["business_objects"] == len(extraction["business_objects"])
    assert extraction["counts"]["structured_slots"] == len(extraction["slots"])
    assert extraction["counts"]["signals"] == len(extraction["signals"])


def test_decision_endpoint_rejects_invalid_input_without_echoing_customer_text():
    private_text = "PRIVATE customer note must not be echoed by validation."
    response = client.post(
        "/api/v1/decide",
        json={"text": private_text, "model": "unsupported", "unexpected": "field"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert private_text not in response.text
