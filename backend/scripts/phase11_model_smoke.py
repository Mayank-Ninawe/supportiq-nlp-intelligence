"""Real-artifact smoke test for Phase 11; run from the repository root."""

from __future__ import annotations

import json
import sys

from app.services.model_registry import ModelInferenceError, ModelUnavailableError, get_model_registry


def main() -> int:
    registry = get_model_registry()
    statuses = registry.get_model_status(load=True)
    print("=== LOCAL MODEL STATUS ===")
    print(json.dumps(statuses, indent=2))

    text = "I need help tracking my order because it has not arrived yet."
    try:
        results = registry.predict_many(text, "both", top_k=5)
    except ModelUnavailableError as exc:
        print("FAIL: both-model smoke test could not run.")
        print(json.dumps({"unavailable_models": exc.unavailable_models, "error_codes": exc.error_codes}, indent=2))
        return 2
    except ModelInferenceError as exc:
        print(f"FAIL: inference failed for {exc.model_id}.")
        return 3

    print("=== REAL ARTIFACT PREDICTIONS ===")
    for model_id, result in results.items():
        if not result.get("intent"):
            print(f"FAIL: {model_id} returned an empty intent.")
            return 4
        score = result.get("score")
        if score is None or not 0.0 <= float(score) <= 1.0:
            print(f"FAIL: {model_id} returned an invalid score.")
            return 5
        print(
            json.dumps(
                {
                    "model": model_id,
                    "intent": result["intent"],
                    "score": round(float(score), 6),
                    "score_semantics": result["score_semantics"],
                    "device": result["device"],
                    "latency_ms": result["latency_ms"],
                }
            )
        )

    print("PASS: both real local models completed inference.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
