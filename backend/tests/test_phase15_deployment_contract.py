from __future__ import annotations

import json
from pathlib import Path
import unittest

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]


class TestPhase15DeploymentContract(unittest.TestCase):
    def test_render_blueprint_uses_single_singapore_cpu_api_and_persistent_cache(self):
        payload = yaml.safe_load((REPO_ROOT / "render.yaml").read_text(encoding="utf-8"))
        self.assertEqual(len(payload["services"]), 1)
        service = payload["services"][0]
        self.assertEqual(service["name"], "supportiq-api")
        self.assertEqual(service["runtime"], "python")
        self.assertEqual(service["region"], "singapore")
        self.assertEqual(service["plan"], "1c-2g")
        self.assertEqual(service["healthCheckPath"], "/health/live")
        self.assertEqual(service["disk"]["mountPath"], "/var/data")
        self.assertEqual(service["disk"]["sizeGB"], 5)
        env = {item["key"]: item for item in service["envVars"]}
        for key in ("HF_MODEL_REPO_ID", "HF_MODEL_REVISION", "HF_TOKEN", "SUPPORTIQ_CORS_ORIGINS"):
            self.assertIs(env[key].get("sync"), False)
        self.assertEqual(env["SUPPORTIQ_DISTILBERT_DEVICE"]["value"], "cpu")

    def test_model_requirements_use_cpu_torch_and_hub_access(self):
        requirements = (REPO_ROOT / "deployment/requirements-api.txt").read_text(encoding="utf-8")
        self.assertIn("torch==2.15.0+cpu", requirements)
        self.assertIn("transformers", requirements)
        self.assertIn("huggingface_hub", requirements)

    def test_vercel_config_has_security_headers_and_environment_example(self):
        config = json.loads((REPO_ROOT / "frontend/vercel.json").read_text(encoding="utf-8"))
        headers = config["headers"][0]["headers"]
        keys = {item["key"] for item in headers}
        self.assertTrue({"X-Content-Type-Options", "Referrer-Policy", "X-Frame-Options"}.issubset(keys))
        env_template = (REPO_ROOT / "frontend/ENV_TEMPLATE.md").read_text(encoding="utf-8")
        self.assertIn("NEXT_PUBLIC_SUPPORTIQ_API_URL=", env_template)
        self.assertIn("YOUR-RENDER-SERVICE", env_template)

    def test_hub_runtime_scripts_require_revision_pin_and_never_print_token(self):
        fetcher = (REPO_ROOT / "deployment/scripts/fetch_model_artifacts.py").read_text(encoding="utf-8")
        self.assertIn("[0-9a-fA-F]{40}", fetcher)
        self.assertIn("HF_TOKEN", fetcher)
        self.assertIn("repo_info, \"private\"", fetcher)
        self.assertNotIn("print(token)", fetcher)
        launcher = (REPO_ROOT / "deployment/scripts/start_render.sh").read_text(encoding="utf-8")
        self.assertIn("--workers 1", launcher)
        self.assertIn("--host 0.0.0.0", launcher)


    def test_phase15_readme_has_no_trailing_whitespace(self):
        readme = (REPO_ROOT / "PHASE_15_README.md").read_text(encoding="utf-8")
        self.assertTrue(
            all(line == line.rstrip(" \t") for line in readme.splitlines()),
            "PHASE_15_README.md must pass git diff --cached --check.",
        )

    def test_production_smoke_exercises_decision_and_extraction(self):
        smoke = (REPO_ROOT / "deployment/scripts/smoke_production.py").read_text(encoding="utf-8")
        self.assertIn("/api/v1/extract", smoke)
        self.assertIn("/api/v1/decide", smoke)
        self.assertIn("configured CPU deployment", smoke)
        self.assertIn("x-request-id", smoke)
        self.assertIn("access-control-allow-origin", smoke)


if __name__ == "__main__":
    unittest.main()
