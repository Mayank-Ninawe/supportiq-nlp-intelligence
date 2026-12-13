"""Run an end-to-end API contract smoke using the repository's trusted local models.

Run from the backend directory with the project virtual environment:
    ..\\.venv\\Scripts\\python.exe scripts\\phase14_fullstack_smoke.py
"""

import json

from fastapi.testclient import TestClient

from app.main import app


SAMPLE_TEXT = (
    "I was charged twice for order ORD-7788 for INR 799, "
    "and my refund is still pending."
)


def assert_span(text: str, item: dict, field: str) -> None:
    start, end = item["start"], item["end"]
    if not (isinstance(start, int) and isinstance(end, int) and 0 <= start < end <= len(text)):
        raise AssertionError(f"Invalid span: {item}")
    if text[start:end] != item[field]:
        raise AssertionError(f"Span does not match original text: {item}")


def main() -> None:
    checks: list[str] = []
    client = TestClient(app)

    readiness = client.get("/health/ready")
    assert readiness.status_code == 200 and readiness.json()["status"] == "ready"
    checks.append("api_readiness")

    capabilities_response = client.get("/api/v1/capabilities")
    assert capabilities_response.status_code == 200
    capabilities = capabilities_response.json()
    assert {item["model_id"] for item in capabilities["model_providers"]} == {"tfidf", "distilbert"}
    assert {item["module_id"] for item in capabilities["modules"]} >= {
        "intent_classification", "information_extraction", "business_intelligence"
    }
    checks.append("phase13_capabilities")

    extraction_response = client.post("/api/v1/extract", json={"text": SAMPLE_TEXT})
    assert extraction_response.status_code == 200
    extraction = extraction_response.json()
    for item in extraction["business_objects"]:
        assert_span(SAMPLE_TEXT, item, "matched_text")
    for item in extraction["slots"]:
        assert_span(SAMPLE_TEXT, item, "text")
    for item in extraction["signals"]:
        assert_span(SAMPLE_TEXT, item, "matched_text")
    checks.append("standalone_information_extraction")

    analysis_response = client.post(
        "/api/v1/analyze", json={"text": SAMPLE_TEXT, "model": "both"}
    )
    assert analysis_response.status_code == 200
    assert set(analysis_response.json()["model_results"]) == {"tfidf", "distilbert"}
    checks.append("both_model_analysis_api")

    decision_response = client.post(
        "/api/v1/decide", json={"text": SAMPLE_TEXT, "model": "both"}
    )
    assert decision_response.status_code == 200
    decision = decision_response.json()
    assert decision["request_id"] == decision_response.headers["X-Request-ID"]
    assert decision["result_scope"] == "business_intelligence_decision"
    assert decision["priority"] in {"P1", "P2", "P3", "P4"}
    assert isinstance(decision["needs_review"], bool)
    assert set(decision["model_results"]) == {"tfidf", "distilbert"}
    for item in decision["extraction"]["business_objects"]:
        assert_span(SAMPLE_TEXT, item, "matched_text")
    for item in decision["extraction"]["slots"]:
        assert_span(SAMPLE_TEXT, item, "text")
    for item in decision["extraction"]["signals"]:
        assert_span(SAMPLE_TEXT, item, "matched_text")
    for item in decision["signal_assessments"]:
        assert_span(SAMPLE_TEXT, item, "matched_text")
    checks.extend([
        "business_decision_orchestration",
        "priority_and_review_contract",
        "request_id_correlation",
        "unicode_span_integrity_through_decision",
    ])

    policy_response = client.get("/api/v1/decision-policy")
    assert policy_response.status_code == 200
    assert len(policy_response.json()["issue_categories"]) == 11
    checks.append("versioned_decision_policy")

    metrics_response = client.get("/api/v1/metrics")
    assert metrics_response.status_code == 200
    metrics = metrics_response.json()
    assert metrics["dataset_scope"] == "synthetic_hybrid"
    assert metrics["production_model_selected"] is None
    checks.append("evaluation_provenance_without_production_winner")

    print("=== PHASE 14 FULL-STACK API SMOKE ===")
    print(json.dumps({
        "checks": checks,
        "check_count": len(checks),
        "inference_status": capabilities["inference_status"],
        "providers": [
            {
                "id": item["model_id"],
                "available": item["available"],
                "device": item.get("device"),
                "model_version": item.get("model_version"),
            }
            for item in capabilities["model_providers"]
        ],
        "decision": {
            "model_agreement": decision["model_agreement"],
            "base_intent": decision["base_intent"],
            "final_intent": decision["final_intent"],
            "issue_category": decision["issue_category"],
            "priority": decision["priority"],
            "needs_review": decision["needs_review"],
            "needs_review_reasons": decision["needs_review_reasons"],
        },
    }, indent=2))
    print(f"PASS: {len(checks)} full-stack API checks passed.")


if __name__ == "__main__":
    main()
