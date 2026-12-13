#!/usr/bin/env python3
"""Read-only plus synthetic-ticket acceptance smoke test for a deployed SupportIQ API."""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from typing import Any

SAMPLE = "🙂 I was charged twice for order ORD-7788; one payment is still pending."


def request_json(url: str, method: str = "GET", body: dict[str, Any] | None = None,
                 headers: dict[str, str] | None = None, timeout: int = 240) -> tuple[int, dict[str, Any], dict[str, str]]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Accept": "application/json",
        **({"Content-Type": "application/json"} if body is not None else {}),
        **(headers or {}),
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            raw = response.read()
            return response.status, (json.loads(raw) if raw else {}), {k.lower(): v for k, v in response.headers.items()}
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            payload = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            payload = {"body": raw[:500].decode("utf-8", errors="replace")}
        raise RuntimeError(f"{method} {url} returned HTTP {exc.code}: {payload}") from exc


def check(condition: bool, label: str, results: list[str]) -> None:
    if not condition:
        raise AssertionError(f"FAILED: {label}")
    results.append(label)
    print(f"PASS: {label}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-url", required=True, help="Base URL, e.g. https://supportiq-api.onrender.com")
    parser.add_argument("--frontend-origin", required=True, help="Exact Vercel production origin, including https://")
    args = parser.parse_args()
    base = args.api_url.rstrip("/")
    results: list[str] = []

    status, live, _ = request_json(f"{base}/health/live")
    check(status == 200 and live.get("status") == "alive", "public liveness endpoint", results)

    status, openapi, _ = request_json(f"{base}/openapi.json")
    paths = openapi.get("paths", {})
    check(status == 200 and "/api/v1/decide" in paths and "/api/v1/extract" in paths,
          "OpenAPI publishes decision and extraction endpoints", results)

    status, capabilities, _ = request_json(f"{base}/api/v1/capabilities")
    providers = {item.get("model_id"): item for item in capabilities.get("model_providers", [])}
    check(status == 200 and capabilities.get("service_status") == "ready", "capabilities endpoint", results)
    check(all(providers.get(key, {}).get("available") for key in ("tfidf", "distilbert")),
          "both private model artifacts load on the production service", results)
    check(all(providers.get(key, {}).get("device") == "cpu" for key in ("tfidf", "distilbert")),
          "both providers run on the configured CPU deployment", results)
    check(capabilities.get("production_model_selected") is None,
          "no production model winner is fabricated", results)

    status, policy, _ = request_json(f"{base}/api/v1/decision-policy")
    check(status == 200 and bool(policy.get("policy_version")) and len(policy.get("issue_categories", [])) == 11,
          "versioned decision policy endpoint", results)

    status, metrics, _ = request_json(f"{base}/api/v1/metrics")
    check(status == 200 and metrics.get("dataset_scope") == "synthetic_hybrid" and
          metrics.get("production_model_selected") is None,
          "evaluation provenance remains explicit", results)

    status, _, cors_headers = request_json(
        f"{base}/api/v1/decide", method="OPTIONS", headers={
            "Origin": args.frontend_origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        })
    check(status in (200, 204) and cors_headers.get("access-control-allow-origin") == args.frontend_origin,
          "exact Vercel origin is allowed by CORS", results)

    status, extraction, extract_headers = request_json(
        f"{base}/api/v1/extract", method="POST", body={"text": SAMPLE})
    check(status == 200 and extraction.get("status") == "success", "standalone extraction API", results)
    check(extraction.get("request_id") == extract_headers.get("x-request-id"),
          "extraction request ID matches response header", results)
    check(any(slot.get("normalized_value") == "ORD-7788" for slot in extraction.get("slots", [])),
          "order ID extraction from synthetic ticket", results)

    status, decision, decision_headers = request_json(
        f"{base}/api/v1/decide", method="POST", body={"text": SAMPLE, "model": "both"})
    check(status == 200 and decision.get("status") == "success", "end-to-end business decision API", results)
    check(decision.get("request_id") == decision_headers.get("x-request-id"),
          "decision request ID matches response header", results)
    check(len(decision.get("model_results", {})) == 2,
          "both classifier providers returned for compare-both request", results)
    check(decision.get("priority") in {"P1", "P2", "P3", "P4"} and isinstance(decision.get("needs_review"), bool),
          "priority and human-review contract", results)
    check(decision.get("extraction", {}).get("counts", {}).get("structured_slots", 0) >= 1,
          "decision response embeds structured extraction evidence", results)

    print(json.dumps({"status": "PASS", "check_count": len(results), "checks": results}, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"PRODUCTION_SMOKE_FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(1)
