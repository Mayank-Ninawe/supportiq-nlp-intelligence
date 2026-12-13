\
from __future__ import annotations

import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app


class TestPhase13BackendContract(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_capabilities_endpoint_returns_full_backend_inventory(self):
        providers = [
            {"id": "tfidf", "name": "TF-IDF + Logistic Regression", "status": "registered", "available": True,
             "model_version": "sha256:tfidf", "device": "cpu", "error_code": None},
            {"id": "distilbert", "name": "Fine-tuned DistilBERT", "status": "load_failed", "available": False,
             "model_version": None, "device": None, "error_code": "artifact_load_failed"},
        ]
        with patch("app.api.routes.capabilities.get_model_registry") as registry:
            registry.return_value.get_model_status.return_value = providers
            response = self.client.get("/api/v1/capabilities")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["service_status"], "ready")
        self.assertEqual(body["inference_status"], "degraded")
        self.assertEqual(body["production_model_selected"], None)
        self.assertEqual({item["module_id"] for item in body["modules"]},
                         {"intent_classification", "information_extraction", "business_intelligence"})
        self.assertEqual(len(body["model_providers"]), 2)

    def test_capabilities_catalog_includes_all_primary_processing_routes(self):
        response = self.client.get("/api/v1/capabilities")
        self.assertEqual(response.status_code, 200)
        endpoints = {(item["method"], item["path"]) for item in response.json()["endpoints"]}
        for endpoint in (
            ("POST", "/api/v1/analyze"),
            ("POST", "/api/v1/extract"),
            ("POST", "/api/v1/decide"),
            ("GET", "/api/v1/decision-policy"),
            ("GET", "/api/v1/capabilities"),
        ):
            self.assertIn(endpoint, endpoints)

    def test_capability_schema_discloses_policy_and_extractor_versions(self):
        body = self.client.get("/api/v1/capabilities").json()
        self.assertTrue(body["policy_version"].startswith("business-policy-v1"))
        self.assertTrue(body["taxonomy_version"].startswith("support-categories-v1"))
        self.assertTrue(body["extractor_version"].startswith("rules-v1"))

    def test_every_response_has_a_server_generated_request_id_and_duration(self):
        first = self.client.get("/health/live", headers={"X-Request-ID": "caller-controlled"})
        second = self.client.get("/health/live")
        self.assertNotEqual(first.headers["X-Request-ID"], "caller-controlled")
        self.assertNotEqual(first.headers["X-Request-ID"], second.headers["X-Request-ID"])
        self.assertGreaterEqual(float(first.headers["X-Process-Time-Ms"]), 0.0)

    def test_common_security_headers_prevent_caching_and_mime_sniffing(self):
        response = self.client.get("/health/live")
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response.headers["Referrer-Policy"], "no-referrer")
        self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_validation_error_has_same_request_id_and_does_not_echo_text(self):
        private_text = "PRIVATE customer message must not be returned to the caller"
        response = self.client.post("/api/v1/extract", json={"text": private_text, "extra": "forbidden"})
        self.assertEqual(response.status_code, 422)
        body = response.json()
        self.assertEqual(body["error"]["code"], "VALIDATION_ERROR")
        self.assertEqual(body["error"]["request_id"], response.headers["X-Request-ID"])
        self.assertNotIn(private_text, response.text)

    def test_not_found_error_uses_the_common_envelope(self):
        response = self.client.get("/api/v1/route-that-does-not-exist")
        self.assertEqual(response.status_code, 404)
        body = response.json()
        self.assertEqual(body["error"]["code"], "HTTP_404")
        self.assertEqual(body["error"]["request_id"], response.headers["X-Request-ID"])

    def test_openapi_lists_phase13_tags_and_all_core_routes(self):
        schema = self.client.get("/openapi.json").json()
        tag_names = {item["name"] for item in schema["tags"]}
        self.assertTrue({"System", "Health", "Analysis", "Extraction", "Business Intelligence", "Capabilities"}.issubset(tag_names))
        for path in ("/api/v1/analyze", "/api/v1/extract", "/api/v1/decide", "/api/v1/capabilities"):
            self.assertIn(path, schema["paths"])

    def test_existing_api_routes_remain_available(self):
        schema = app.openapi()["paths"]
        for path in (
            "/api/v1/health", "/api/v1/model-info", "/api/v1/metrics", "/api/v1/taxonomy",
            "/api/v1/examples", "/api/v1/analyze", "/api/v1/extract", "/api/v1/decide",
            "/api/v1/decision-policy", "/api/v1/capabilities", "/health/live", "/health/ready",
        ):
            self.assertIn(path, schema)

    def test_cors_exposes_request_id_and_process_time_headers(self):
        response = self.client.get("/health/live", headers={"Origin": "http://localhost:3000"})
        self.assertEqual(response.status_code, 200)
        exposed = response.headers.get("access-control-expose-headers", "").lower()
        self.assertIn("x-request-id", exposed)
        self.assertIn("x-process-time-ms", exposed)


if __name__ == "__main__":
    unittest.main()
