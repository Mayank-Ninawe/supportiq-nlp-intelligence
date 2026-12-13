from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from app.services.model_registry import TfidfPredictor, ModelRegistry, ModelUnavailableError
from app.services import model_registry as registry_module


class FakeEstimator:
    classes_ = ["track_order", "refund_status", "cancel_order"]

    def predict(self, values):
        return ["track_order"]

    def predict_proba(self, values):
        return [[0.80, 0.15, 0.05]]


class FakeRegistry:
    def get_model_status(self, load=True):
        return [
            {
                "id": "tfidf",
                "name": "TF-IDF + Logistic Regression",
                "status": "registered",
                "available": True,
                "model_version": "sha256:testtfidf",
                "device": "cpu",
                "error_code": None,
            },
            {
                "id": "distilbert",
                "name": "Fine-tuned DistilBERT",
                "status": "registered",
                "available": True,
                "model_version": "sha256:testbert",
                "device": "cpu",
                "error_code": None,
            },
        ]

    def get_intents(self):
        return ["track_order", "refund_status", "cancel_order"]

    def predict_many(self, text, selection, top_k=5):
        if selection == "both":
            keys = ["tfidf", "distilbert"]
        else:
            keys = [selection]
        return {
            key: {
                "model_version": "sha256:test" + key,
                "intent": "track_order",
                "score": 0.8,
                "score_semantics": "uncalibrated_probability",
                "top_k": [{"intent": "track_order", "score": 0.8}],
                "latency_ms": 1.25,
                "device": "cpu",
            }
            for key in keys
        }


class MissingDistilBertRegistry(FakeRegistry):
    def predict_many(self, text, selection, top_k=5):
        raise ModelUnavailableError(["distilbert"], {"distilbert": "artifact_missing"})


class TestPhase11Adapters(unittest.TestCase):
    def test_tfidf_adapter_returns_intent_and_ranked_scores(self):
        adapter = TfidfPredictor(FakeEstimator(), "sha256:unit-test")
        result = adapter.predict("I need help tracking my order")
        self.assertEqual(result["intent"], "track_order")
        self.assertAlmostEqual(result["score"], 0.80)
        self.assertEqual(result["top_k"][0]["intent"], "track_order")
        self.assertEqual(result["score_semantics"], "uncalibrated_probability")

    def test_registry_loads_a_trusted_local_tfidf_pipeline(self):
        training_texts = [
            "track my order shipment package delivery",
            "where is my parcel order delivery",
            "refund my purchase payment back",
            "please return my money payment refund",
        ]
        training_labels = ["track_order", "track_order", "request_refund", "request_refund"]
        pipeline = Pipeline(
            [
                ("tfidf", TfidfVectorizer(ngram_range=(1, 2))),
                ("classifier", LogisticRegression(max_iter=200, random_state=42)),
            ]
        )
        pipeline.fit(training_texts, training_labels)

        with tempfile.TemporaryDirectory() as temporary_directory:
            artifact_path = Path(temporary_directory) / "tfidf_test.joblib"
            joblib.dump(pipeline, artifact_path)
            missing_bert_path = Path(temporary_directory) / "missing_distilbert"
            with patch.dict(
                os.environ,
                {
                    "SUPPORTIQ_TFIDF_MODEL_PATH": str(artifact_path),
                    "SUPPORTIQ_DISTILBERT_MODEL_DIR": str(missing_bert_path),
                },
            ):
                registry = ModelRegistry()
                results = registry.predict_many("track my parcel order delivery", "tfidf")

        self.assertEqual(set(results), {"tfidf"})
        self.assertIn(results["tfidf"]["intent"], {"track_order", "request_refund"})
        self.assertGreaterEqual(results["tfidf"]["score"], 0.0)
        self.assertLessEqual(results["tfidf"]["score"], 1.0)

    def test_missing_local_artifacts_are_not_silently_replaced(self):
        registry = ModelRegistry()

        class ExistingPath:
            def exists(self):
                return True

        registry.tfidf_path = ExistingPath()
        registry.distilbert_path = ExistingPath()
        with patch.object(registry, "_load_tfidf", side_effect=RuntimeError("unreadable")):
            with patch.object(registry, "_load_distilbert", side_effect=RuntimeError("unreadable")):
                with self.assertRaises(ModelUnavailableError) as context:
                    registry.predict_many("A message long enough to pass validation", "both")
        self.assertEqual(set(context.exception.unavailable_models), {"tfidf", "distilbert"})


class TestPhase11RequestSchema(unittest.TestCase):
    def test_model_selection_values(self):
        from app.schemas.analysis import AnalysisRequest

        for selected in ("tfidf", "distilbert", "both"):
            payload = AnalysisRequest(text="Please help me track my order", model=selected)
            self.assertEqual(payload.model, selected)

    def test_decision_model_only_allowed_for_both(self):
        from app.schemas.analysis import AnalysisRequest

        with self.assertRaises(ValueError):
            AnalysisRequest(
                text="Please help me track my order",
                model="tfidf",
                decision_model="tfidf",
            )


class TestPhase11API(unittest.TestCase):
    def setUp(self):
        from fastapi.testclient import TestClient
        from app.main import app

        self.app = app
        self.TestClient = TestClient
        self.original_registry = registry_module._registry
        registry_module._registry = FakeRegistry()
        self.client = self.TestClient(self.app)

    def tearDown(self):
        registry_module._registry = self.original_registry

    def test_analyze_returns_prediction_and_request_id(self):
        response = self.client.post(
            "/api/v1/analyze",
            json={"text": "Please help me track my order", "model": "tfidf"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("X-Request-ID", response.headers)
        body = response.json()
        self.assertEqual(body["status"], "success")
        self.assertEqual(body["model_results"]["tfidf"]["intent"], "track_order")
        self.assertEqual(body["result_scope"], "intent_classification_only")
        self.assertFalse(body["decision_model_applied"])

    def test_both_returns_two_model_results(self):
        response = self.client.post(
            "/api/v1/analyze",
            json={"text": "Please help me track my order", "model": "both", "decision_model": "distilbert"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.json()["model_results"]), {"tfidf", "distilbert"})
        self.assertEqual(response.json()["decision_model_requested"], "distilbert")
        self.assertFalse(response.json()["decision_model_applied"])

    def test_invalid_text_uses_common_validation_envelope(self):
        response = self.client.post(
            "/api/v1/analyze",
            json={"text": "short", "model": "tfidf"},
        )
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")
        self.assertNotIn("\"short\"", response.text)

    def test_model_info_and_taxonomy_are_runtime_backed(self):
        info = self.client.get("/api/v1/model-info")
        taxonomy = self.client.get("/api/v1/taxonomy")
        self.assertEqual(info.status_code, 200)
        self.assertTrue(info.json()["inference_enabled"])
        taxonomy_body = taxonomy.json()
        self.assertEqual(taxonomy_body["intents"][0], "track_order")
        self.assertEqual(taxonomy_body["priority_policy_status"], "implemented_v1")
        self.assertEqual(len(taxonomy_body["issue_categories"]), 11)
        self.assertEqual(taxonomy_body["priority_levels"], ["P1", "P2", "P3", "P4"])

    def test_both_does_not_return_partial_results_when_a_model_is_missing(self):
        registry_module._registry = MissingDistilBertRegistry()
        response = self.client.post(
            "/api/v1/analyze",
            json={"text": "Please help me track my order", "model": "both"},
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["error"]["code"], "MODEL_NOT_AVAILABLE")
        self.assertEqual(response.json()["error"]["details"]["unavailable_models"], ["distilbert"])

    def test_metrics_endpoint_reads_phase10_report(self):
        response = self.client.get("/api/v1/metrics")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["dataset_scope"], "synthetic_hybrid")
        self.assertEqual(body["test_rows"], 2428)
        self.assertIsNone(body["production_model_selected"])

    def test_runtime_health_is_visible(self):
        response = self.client.get("/api/v1/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ready")

    def test_existing_root_and_health_routes_remain_available(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/health/live").status_code, 200)
        ready = self.client.get("/health/ready")
        self.assertEqual(ready.status_code, 200)
        self.assertTrue(ready.json()["capabilities"]["analysis"])


if __name__ == "__main__":
    unittest.main()
