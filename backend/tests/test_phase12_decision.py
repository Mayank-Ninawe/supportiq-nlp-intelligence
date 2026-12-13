from __future__ import annotations

import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.schemas.decision import DecisionRequest
from app.services.decision_service import (
    CATEGORY_DESCRIPTIONS,
    INTENT_TO_CATEGORY,
    get_decision_policy,
    make_business_decision,
)


class FakeRegistry:
    def __init__(self, outputs):
        self.outputs = outputs

    def predict_many(self, text, selection, top_k=5):
        requested = ["tfidf", "distilbert"] if selection == "both" else [selection]
        return {key: self.outputs[key] for key in requested}


def prediction(intent, ranked=None):
    ranked = ranked or [(intent, 0.80), ("complaint", 0.10), ("review", 0.05)]
    return {
        "model_version": "sha256:test",
        "intent": intent,
        "score": ranked[0][1],
        "score_semantics": "uncalibrated_probability",
        "top_k": [{"intent": label, "score": score} for label, score in ranked],
        "latency_ms": 1.25,
        "device": "cpu",
    }


class TestPhase12Policy(unittest.TestCase):
    def test_all_27_known_intents_have_exactly_one_category(self):
        self.assertEqual(len(INTENT_TO_CATEGORY), 27)
        self.assertEqual(set(CATEGORY_DESCRIPTIONS), set(INTENT_TO_CATEGORY.values()))
        self.assertEqual(len(CATEGORY_DESCRIPTIONS), 11)

    def test_policy_is_versioned_and_discloses_manual_taxonomy(self):
        policy = get_decision_policy()
        self.assertEqual(policy["policy_version"], "business-policy-v1.0.0")
        self.assertEqual(policy["taxonomy_version"], "support-categories-v1.0.0")
        self.assertIn("manually authored", policy["note"])
        self.assertEqual(len(policy["intent_to_category"]), 27)

    def test_refund_pending_refines_get_refund_to_track_refund_when_candidate_exists(self):
        outputs = {
            "tfidf": prediction("get_refund", [("get_refund", .82), ("track_refund", .12), ("complaint", .03)]),
        }
        request = DecisionRequest(text="My refund is still pending, please check the refund status.", model="tfidf")
        with patch("app.services.decision_service.get_model_registry", return_value=FakeRegistry(outputs)):
            result = make_business_decision(request, "req-1")
        self.assertEqual(result.base_intent, "get_refund")
        self.assertEqual(result.final_intent, "track_refund")
        self.assertEqual(result.issue_category, "REFUND")
        self.assertEqual(result.refinement_rule_id, "REFINE-REFUND_PENDING-001")

    def test_signal_target_outside_top_k_keeps_base_and_requires_review(self):
        outputs = {"tfidf": prediction("complaint", [("complaint", .8), ("review", .1)])}
        request = DecisionRequest(text="My refund is still pending, please check the refund status.", model="tfidf")
        with patch("app.services.decision_service.get_model_registry", return_value=FakeRegistry(outputs)):
            result = make_business_decision(request, "req-2")
        self.assertEqual(result.final_intent, "complaint")
        self.assertIn("SIGNAL_TARGET_NOT_IN_MODEL_TOP_K", result.needs_review_reasons)
        self.assertTrue(result.needs_review)

    def test_negated_duplicate_charge_does_not_raise_payment_priority(self):
        outputs = {"tfidf": prediction("payment_issue")}
        request = DecisionRequest(text="I was not charged twice for this order; please verify.", model="tfidf")
        with patch("app.services.decision_service.get_model_registry", return_value=FakeRegistry(outputs)):
            result = make_business_decision(request, "req-3")
        assessment = next(item for item in result.signal_assessments if item.signal_code == "DUPLICATE_CHARGE")
        self.assertEqual(assessment.status, "negated")
        self.assertEqual(result.priority, "P3")
        self.assertEqual(result.priority_rule_id, "PRI-DEFAULT-001")

    def test_resolved_duplicate_charge_does_not_raise_payment_priority(self):
        outputs = {"tfidf": prediction("payment_issue")}
        request = DecisionRequest(text="I was charged twice, but the charge was reversed already.", model="tfidf")
        with patch("app.services.decision_service.get_model_registry", return_value=FakeRegistry(outputs)):
            result = make_business_decision(request, "req-4")
        assessment = next(item for item in result.signal_assessments if item.signal_code == "DUPLICATE_CHARGE")
        self.assertEqual(assessment.status, "resolved")
        self.assertEqual(result.priority, "P3")

    def test_active_duplicate_charge_gets_p2(self):
        outputs = {"tfidf": prediction("payment_issue")}
        request = DecisionRequest(text="I was charged twice for my latest order.", model="tfidf")
        with patch("app.services.decision_service.get_model_registry", return_value=FakeRegistry(outputs)):
            result = make_business_decision(request, "req-5")
        self.assertEqual(result.priority, "P2")
        self.assertEqual(result.priority_rule_id, "PRI-FINANCIAL-001")

    def test_active_unauthorized_access_gets_p1_and_needs_review(self):
        outputs = {"tfidf": prediction("contact_human_agent")}
        request = DecisionRequest(text="I noticed unauthorized access to my account yesterday.", model="tfidf")
        with patch("app.services.decision_service.get_model_registry", return_value=FakeRegistry(outputs)):
            result = make_business_decision(request, "req-6")
        self.assertEqual(result.priority, "P1")
        self.assertTrue(result.needs_review)
        self.assertIn("HIGH_RISK_SECURITY_SIGNAL_REQUIRES_HUMAN_REVIEW", result.needs_review_reasons)

    def test_low_impact_information_intent_gets_p4(self):
        outputs = {"tfidf": prediction("newsletter_subscription")}
        request = DecisionRequest(text="Please help me subscribe to your newsletter updates.", model="tfidf")
        with patch("app.services.decision_service.get_model_registry", return_value=FakeRegistry(outputs)):
            result = make_business_decision(request, "req-7")
        self.assertEqual(result.priority, "P4")
        self.assertEqual(result.priority_rule_id, "PRI-INFORMATIONAL-001")

    def test_low_uncalibrated_ranking_margin_requires_review(self):
        outputs = {"tfidf": prediction("track_order", [("track_order", .51), ("place_order", .49)])}
        request = DecisionRequest(text="Can you help me track my order today please?", model="tfidf")
        with patch("app.services.decision_service.get_model_registry", return_value=FakeRegistry(outputs)):
            result = make_business_decision(request, "req-8")
        self.assertAlmostEqual(result.ranking_margin, .02)
        self.assertIn("LOW_UNCALIBRATED_RANKING_MARGIN", result.needs_review_reasons)
        self.assertIn("uncalibrated", result.ranking_margin_semantics.lower())

    def test_disagreeing_models_without_decision_selection_are_unresolved(self):
        outputs = {
            "tfidf": prediction("track_order"),
            "distilbert": prediction("payment_issue"),
        }
        request = DecisionRequest(text="Please review my support request about the latest order.", model="both")
        with patch("app.services.decision_service.get_model_registry", return_value=FakeRegistry(outputs)):
            result = make_business_decision(request, "req-9")
        self.assertEqual(result.model_agreement, "disagreement")
        self.assertIsNone(result.final_intent)
        self.assertIsNone(result.issue_category)
        self.assertEqual(result.decision_status, "unresolved")
        self.assertIn("MODEL_DISAGREEMENT", result.needs_review_reasons)

    def test_explicit_decision_model_selects_one_but_keeps_disagreement_review(self):
        outputs = {
            "tfidf": prediction("track_order"),
            "distilbert": prediction("payment_issue"),
        }
        request = DecisionRequest(
            text="Please review my support request about the latest order.", model="both", decision_model="tfidf"
        )
        with patch("app.services.decision_service.get_model_registry", return_value=FakeRegistry(outputs)):
            result = make_business_decision(request, "req-10")
        self.assertEqual(result.selected_model, "tfidf")
        self.assertEqual(result.final_intent, "track_order")
        self.assertTrue(result.needs_review)
        self.assertIn("MODEL_DISAGREEMENT", result.needs_review_reasons)

    def test_agreeing_models_use_request_scoped_consensus(self):
        outputs = {"tfidf": prediction("track_order"), "distilbert": prediction("track_order")}
        request = DecisionRequest(text="Please review my support request about the latest order.", model="both")
        with patch("app.services.decision_service.get_model_registry", return_value=FakeRegistry(outputs)):
            result = make_business_decision(request, "req-11")
        self.assertEqual(result.model_agreement, "agreement")
        self.assertEqual(result.selected_model, "consensus")
        self.assertEqual(result.final_intent, "track_order")

    def test_unknown_intent_is_not_silently_mapped(self):
        outputs = {"tfidf": prediction("new_unknown_intent")}
        request = DecisionRequest(text="Please review my support request about the latest order.", model="tfidf")
        with patch("app.services.decision_service.get_model_registry", return_value=FakeRegistry(outputs)):
            result = make_business_decision(request, "req-12")
        self.assertIsNone(result.issue_category)
        self.assertIn("UNMAPPED_INTENT", result.needs_review_reasons)

    def test_priority_does_not_claim_automatic_action(self):
        outputs = {"tfidf": prediction("payment_issue")}
        request = DecisionRequest(text="I was charged twice for my latest order.", model="tfidf")
        with patch("app.services.decision_service.get_model_registry", return_value=FakeRegistry(outputs)):
            result = make_business_decision(request, "req-13")
        self.assertIn("No ticket", result.note)
        self.assertNotIn("action", result.model_dump())

    def test_exact_original_text_is_preserved_for_extraction_offsets(self):
        text = "   Order ID: ORD-88. I was charged twice.   "
        outputs = {"tfidf": prediction("payment_issue")}
        request = DecisionRequest(text=text, model="tfidf")
        with patch("app.services.decision_service.get_model_registry", return_value=FakeRegistry(outputs)):
            result = make_business_decision(request, "req-14")
        order_id = next(item for item in result.extraction.slots if item.slot_type == "ORDER_ID")
        self.assertEqual(text[order_id.start : order_id.end], "ORD-88")


class TestPhase12API(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_decide_endpoint_returns_explainable_decision_and_request_id(self):
        outputs = {"tfidf": prediction("payment_issue")}
        with patch("app.services.decision_service.get_model_registry", return_value=FakeRegistry(outputs)):
            response = self.client.post(
                "/api/v1/decide",
                json={"text": "I was charged twice for my latest order.", "model": "tfidf"},
            )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["status"], "success")
        self.assertTrue(body["request_id"])
        self.assertEqual(response.headers.get("X-Request-ID"), body["request_id"])
        self.assertEqual(body["priority"], "P2")
        self.assertIn("decision_reasons", body)

    def test_decision_policy_endpoint_publishes_taxonomy_and_priority_rules(self):
        response = self.client.get("/api/v1/decision-policy")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(len(body["issue_categories"]), 11)
        self.assertEqual(len(body["intent_to_category"]), 27)
        self.assertTrue(body["priority_rules"])

    def test_taxonomy_endpoint_exposes_phase12_categories_and_status(self):
        with patch("app.api.routes.system.get_model_registry") as registry:
            registry.return_value.get_intents.return_value = sorted(INTENT_TO_CATEGORY)
            response = self.client.get("/api/v1/taxonomy")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(len(body["issue_categories"]), 11)
        self.assertEqual(body["priority_policy_status"], "implemented_v1")

    def test_decision_request_rejects_unknown_properties(self):
        response = self.client.post(
            "/api/v1/decide",
            json={"text": "Please check my customer support request.", "priority": "P1"},
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")

    def test_single_model_request_cannot_select_decision_model(self):
        response = self.client.post(
            "/api/v1/decide",
            json={"text": "Please check my customer support request.", "model": "tfidf", "decision_model": "tfidf"},
        )
        self.assertEqual(response.status_code, 422)

    def test_existing_analyze_and_extract_endpoints_remain_registered(self):
        paths = app.openapi()["paths"]
        self.assertIn("/api/v1/analyze", paths)
        self.assertIn("/api/v1/extract", paths)
        self.assertIn("/api/v1/decide", paths)


if __name__ == "__main__":
    unittest.main()
