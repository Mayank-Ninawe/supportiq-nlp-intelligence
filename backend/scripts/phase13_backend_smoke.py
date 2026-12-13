\
"""End-to-end ASGI smoke test using the real local classifier artifacts."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient

from app.main import app


def main() -> None:
    client = TestClient(app)
    report = {"checks": [], "model_providers": [], "decision": {}}

    def check(name: str, condition: bool) -> None:
        if not condition:
            raise RuntimeError(f"Phase 13 smoke check failed: {name}")
        report["checks"].append(name)

    live = client.get("/health/live")
    check("liveness", live.status_code == 200 and live.json()["status"] == "alive")
    check("request_id_header", bool(live.headers.get("X-Request-ID")))
    check("process_time_header", float(live.headers.get("X-Process-Time-Ms", "-1")) >= 0)

    capabilities = client.get("/api/v1/capabilities")
    check("capabilities_contract", capabilities.status_code == 200)
    cap = capabilities.json()
    check("extraction_module_active", next(item for item in cap["modules"] if item["module_id"] == "information_extraction")["status"] == "active")
    check("business_intelligence_module_active", next(item for item in cap["modules"] if item["module_id"] == "business_intelligence")["status"] == "active")
    report["model_providers"] = [
        {"id": item["model_id"], "available": item["available"], "device": item["device"], "model_version": item["model_version"]}
        for item in cap["model_providers"]
    ]
    check("both_real_models_available", {item["id"] for item in report["model_providers"] if item["available"]} == {"tfidf", "distilbert"})

    sample = "I was charged twice for order ORD-7788 and my refund is still pending."
    analyze = client.post("/api/v1/analyze", json={"text": sample, "model": "both"})
    check("real_analyze_api", analyze.status_code == 200 and set(analyze.json()["model_results"]) == {"tfidf", "distilbert"})

    extract = client.post("/api/v1/extract", json={"text": sample})
    check("extraction_api", extract.status_code == 200 and extract.json()["status"] == "success")

    decide = client.post("/api/v1/decide", json={"text": sample, "model": "both"})
    check("decision_api", decide.status_code == 200 and decide.json()["status"] == "success")
    decision = decide.json()
    check("decision_has_priority_and_review", decision["priority"] in {"P1", "P2", "P3", "P4"} and isinstance(decision["needs_review"], bool))
    check("decision_request_id_consistent", decision["request_id"] == decide.headers.get("X-Request-ID"))
    report["decision"] = {
        "model_agreement": decision["model_agreement"],
        "base_intent": decision["base_intent"],
        "final_intent": decision["final_intent"],
        "issue_category": decision["issue_category"],
        "priority": decision["priority"],
        "needs_review": decision["needs_review"],
        "needs_review_reasons": decision["needs_review_reasons"],
    }

    policy = client.get("/api/v1/decision-policy")
    check("decision_policy_api", policy.status_code == 200 and len(policy.json()["intent_to_category"]) == 27)
    metrics = client.get("/api/v1/metrics")
    check("evaluation_metrics_api", metrics.status_code == 200 and metrics.json()["production_model_selected"] is None)

    print("=== PHASE 13 REAL BACKEND SMOKE ===")
    print(json.dumps(report, indent=2))
    print(f"PASS: {len(report['checks'])} end-to-end backend checks passed.")


if __name__ == "__main__":
    main()
