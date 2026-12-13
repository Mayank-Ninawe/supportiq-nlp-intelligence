"""Read the committed Phase 10 evaluation summary for the API metrics endpoint."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_METRICS_PATH = REPO_ROOT / "reports" / "model_comparison" / "model_selection_summary.json"


def get_metrics_summary(path: Path | None = None) -> dict[str, Any]:
    metrics_path = path or Path(os.getenv("SUPPORTIQ_METRICS_PATH", str(DEFAULT_METRICS_PATH)))
    if not metrics_path.is_absolute():
        metrics_path = REPO_ROOT / metrics_path

    if not metrics_path.is_file():
        return {
            "status": "not_available",
            "dataset_scope": "synthetic_hybrid",
            "test_rows": None,
            "models": [],
            "model_selection_status": "not_available",
            "production_model_selected": None,
            "note": "The committed model-selection summary was not found; no metrics are fabricated.",
            "limitations": ["Evaluation summary file is unavailable."],
        }

    try:
        payload = json.loads(metrics_path.read_text(encoding="utf-8"))
        test_rows = int(payload["test_rows"])
        tfidf_f1 = float(payload["tfidf_macro_f1"])
        distilbert_f1 = float(payload["distilbert_macro_f1"])
    except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
        raise RuntimeError("The model-selection summary is invalid.") from exc

    if test_rows <= 0 or not (0 <= tfidf_f1 <= 1 and 0 <= distilbert_f1 <= 1):
        raise RuntimeError("The model-selection summary contains out-of-range metrics.")

    return {
        "status": "published",
        "dataset_scope": "synthetic_hybrid",
        "test_rows": test_rows,
        "models": [
            {"id": "tfidf", "macro_f1": tfidf_f1},
            {"id": "distilbert", "macro_f1": distilbert_f1},
        ],
        "model_selection_status": str(payload.get("status", "unknown")),
        "production_model_selected": payload.get("production_model_selected"),
        "note": (
            "These are held-out metrics on the Bitext synthetic/hybrid dataset, not verified production-ticket performance. "
            "No production model has been selected."
        ),
        "limitations": [
            "The source dataset is synthetic/hybrid and is not established as representative production traffic.",
            "Manual similarity review is partial and assistant-assisted, not independent domain-expert validation.",
            "Confidence calibration has not been evaluated; prediction scores are ranking probabilities, not calibrated confidence.",
            "Production model selection remains open.",
        ],
    }
