"""Real-artifact smoke test for Phase 12 (loads the existing local models)."""

from __future__ import annotations

import json

from app.schemas.decision import DecisionRequest
from app.services.decision_service import make_business_decision


def main() -> None:
    text = "I was charged twice for order ORD-7788 and my refund is still pending."
    payload = DecisionRequest(text=text, model="both")
    result = make_business_decision(payload, request_id="phase12-real-artifact-smoke")
    output = {
        "status": result.status,
        "model_agreement": result.model_agreement,
        "selected_model": result.selected_model,
        "base_intent": result.base_intent,
        "final_intent": result.final_intent,
        "issue_category": result.issue_category,
        "priority": result.priority,
        "priority_rule_id": result.priority_rule_id,
        "needs_review": result.needs_review,
        "needs_review_reasons": result.needs_review_reasons,
        "signal_assessments": [item.model_dump() for item in result.signal_assessments],
        "model_versions": {
            key: value.model_version for key, value in result.model_results.items()
        },
        "note": result.note,
    }
    print("=== PHASE 12 REAL LOCAL MODEL DECISION SMOKE ===")
    print(json.dumps(output, indent=2))
    assert result.status == "success"
    assert set(result.model_results) == {"tfidf", "distilbert"}
    assert any(item.signal_code == "DUPLICATE_CHARGE" for item in result.signal_assessments)
    assert result.priority in {"P1", "P2", "P3", "P4"}
    print("PASS: both existing local classifiers completed Phase 12 decision orchestration.")


if __name__ == "__main__":
    main()
