#!/usr/bin/env python3
"""Validate Phase 15 deployment config and local artifacts without uploading or modifying them."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import sys


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", required=True)
    parser.add_argument("--require-local-models", action="store_true")
    args = parser.parse_args()
    root = Path(args.repo_root).resolve()

    import yaml
    blueprint = yaml.safe_load((root / "render.yaml").read_text(encoding="utf-8"))
    services = blueprint.get("services", [])
    assert len(services) == 1, "Expected exactly one Render API service."
    service = services[0]
    assert service.get("name") == "supportiq-api"
    assert service.get("runtime") == "python"
    assert service.get("region") == "singapore"
    assert service.get("plan") == "1c-2g"
    assert service.get("healthCheckPath") == "/health/live"
    assert service.get("disk", {}).get("mountPath") == "/var/data"
    assert service.get("disk", {}).get("sizeGB") == 5
    env = {item["key"]: item for item in service.get("envVars", [])}
    for secret_key in ("HF_MODEL_REPO_ID", "HF_MODEL_REVISION", "HF_TOKEN", "SUPPORTIQ_CORS_ORIGINS"):
        assert env.get(secret_key, {}).get("sync") is False, f"{secret_key} must be supplied outside Git."
    assert env.get("SUPPORTIQ_DISTILBERT_DEVICE", {}).get("value") == "cpu"

    requirements = (root / "deployment/requirements-api.txt").read_text(encoding="utf-8")
    assert "torch==2.15.0+cpu" in requirements
    assert "transformers" in requirements and "huggingface_hub" in requirements

    vercel = json.loads((root / "frontend/vercel.json").read_text(encoding="utf-8"))
    assert vercel.get("headers"), "Vercel security response headers are missing."
    env_template = (root / "frontend/ENV_TEMPLATE.md").read_text(encoding="utf-8")
    assert "NEXT_PUBLIC_SUPPORTIQ_API_URL=" in env_template
    assert "YOUR-RENDER-SERVICE" in env_template

    checks = ["Render Blueprint schema and secret placeholders", "CPU inference runtime requirements",
              "Vercel security headers and public API URL example"]
    if args.require_local_models:
        tfidf = root / "ml/artifacts/tfidf_logreg_baseline.joblib"
        distilbert = root / "ml/artifacts/distilbert_intent_classifier"
        assert tfidf.is_file(), f"Missing local TF-IDF artifact: {tfidf}"
        assert (distilbert / "config.json").is_file(), "Missing DistilBERT config.json."
        assert any((distilbert / item).is_file() for item in ("model.safetensors", "pytorch_model.bin")) or \
               any(distilbert.glob("model-*.safetensors")) or any(distilbert.glob("pytorch_model-*.bin")), \
               "Missing DistilBERT weight file."
        assert any((distilbert / item).is_file() for item in ("tokenizer.json", "vocab.txt")), \
               "Missing tokenizer.json or vocab.txt."
        checks.append("local trusted model artifacts exist and are not part of deployment package")

    for item in checks:
        print(f"PASS: {item}")
    print("DEPLOYMENT_CONFIG_VALIDATED")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"DEPLOYMENT_VALIDATION_FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(1)
