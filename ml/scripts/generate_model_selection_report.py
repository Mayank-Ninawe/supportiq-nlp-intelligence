#!/usr/bin/env python3
"""Assemble Phase 10 evidence into a model-selection review document.

The generator intentionally does not auto-select a production winner. Human
review of near-duplicate candidates and deployment constraints is required.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = ROOT / "reports" / "model_comparison"
DOC_PATH = ROOT / "docs" / "ml" / "MODEL_SELECTION_REPORT.md"


def read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError(f"Expected JSON object: {path}")
    return value


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def fmt(value: Any, digits: int = 6) -> str:
    if value is None:
        return "Not available"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def fmt_optional_number(row: dict[str, str], key: str, digits: int = 6) -> str:
    raw = row.get(key)

    if raw is None or not raw.strip() or raw.strip().lower() in {"none", "null"}:
        return "N/A"

    try:
        return fmt(float(raw), digits)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"Benchmark field {key!r} contains a non-numeric value: {raw!r}"
        ) from exc


def run() -> dict[str, Any]:
    required = [
        REPORT_DIR / "comparative_metrics.json",
        REPORT_DIR / "statistical_comparison.json",
        REPORT_DIR / "near_duplicate_summary.json",
        REPORT_DIR / "benchmark_metadata.json",
        REPORT_DIR / "benchmark_results.csv",
        REPORT_DIR / "integrity_check.json",
    ]
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        raise FileNotFoundError("Missing Phase 10 evidence:\n" + "\n".join(missing))

    comparison = read_json(required[0])
    statistical = read_json(required[1])
    audit = read_json(required[2])
    benchmark_meta = read_json(required[3])
    benchmark_rows = read_csv(required[4])
    integrity = read_json(required[5])

    if audit.get("semantic_method") is None:
        raise ValueError("Semantic near-duplicate audit has not been completed; run the full audit, not --lexical-only.")
    if integrity.get("status") != "passed":
        raise ValueError("Integrity verification is not marked passed")

    left = comparison["models"]["tfidf_logistic_regression"]
    right = comparison["models"]["distilbert"]
    bootstrap = statistical.get("paired_bootstrap", {})
    mcnemar = statistical.get("mcnemar_exact_two_sided", {})

    cpu_rows = [row for row in benchmark_rows if row.get("device") == "cpu"]
    distil_gpu = [row for row in benchmark_rows if row.get("model") == "DistilBERT" and row.get("device") == "cuda"]
    tfidf_cpu = [row for row in cpu_rows if row.get("model", "").startswith("TF-IDF")]
    distil_cpu = [row for row in cpu_rows if row.get("model") == "DistilBERT"]

    def benchmark_table(rows: list[dict[str, str]]) -> str:
        if not rows:
            return "No benchmark rows available."
        lines = ["| Model | Device | Batch | Single p50 (ms) | Single p95 (ms) | Batch ms/sample | Samples/sec | Process peak RAM (MB, run-cumulative) | GPU peak (MB) | Artifact (MB) |",
                 "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for row in rows:
            lines.append(
                f"| {row.get('model')} | {row.get('device')} | {row.get('batch_size')} | "
                f"{fmt(float(row['single_p50_ms']))} | {fmt(float(row['single_p95_ms']))} | "
                f"{fmt(float(row['batch_median_ms_per_sample']))} | "
                f"{fmt(float(row['batch_median_samples_per_second'],))} | "
                f"{fmt_optional_number(row, 'process_peak_working_set_mb_cumulative')} | "
                f"{fmt_optional_number(row, 'cuda_peak_allocated_mb')} | "
                f"{fmt(float(row['artifact_size_mb']))} |"
            )
        return "\n".join(lines)

    report = f"""# SupportIQ — Phase 10 Model Selection Review

## Decision status

**HUMAN REVIEW REQUIRED — no production model is automatically selected by this report.**

This report consolidates the saved-test comparison, paired statistical analysis,
near-duplicate candidate audit and local inference benchmarks. Similarity
candidates are not proof of leakage; the candidate pairs must be manually
reviewed before concluding that the current test score estimates generalization.

## Dataset and evaluation integrity

- Dataset: {comparison.get('dataset')}
- Test rows: {comparison.get('test_rows')}
- Intent classes: {comparison.get('intent_classes')}
- Test split SHA256: `{comparison.get('test_split_sha256')}`
- Integrity checks passed: {integrity.get('check_count')}
- Models were evaluated against aligned row numbers and the actual `intent` values
  from the same processed test split.
- The test split was not used for tuning or retraining in this comparison.

## Held-out test metrics

| Metric | TF-IDF + Logistic Regression | DistilBERT | DistilBERT − TF-IDF |
|---|---:|---:|---:|
| Accuracy | {fmt(left['accuracy'])} | {fmt(right['accuracy'])} | {fmt(comparison['delta_distilbert_minus_tfidf']['accuracy'])} |
| Macro Precision | {fmt(left['macro_precision'])} | {fmt(right['macro_precision'])} | {fmt(comparison['delta_distilbert_minus_tfidf']['macro_precision'])} |
| Macro Recall | {fmt(left['macro_recall'])} | {fmt(right['macro_recall'])} | {fmt(comparison['delta_distilbert_minus_tfidf']['macro_recall'])} |
| Macro F1 | {fmt(left['macro_f1'])} | {fmt(right['macro_f1'])} | {fmt(comparison['delta_distilbert_minus_tfidf']['macro_f1'])} |
| Weighted F1 | {fmt(left['weighted_f1'])} | {fmt(right['weighted_f1'])} | {fmt(comparison['delta_distilbert_minus_tfidf']['weighted_f1'])} |

## Paired statistical comparison

- TF-IDF-only correct outcomes: {mcnemar.get('tfidf_only_correct')}
- DistilBERT-only correct outcomes: {mcnemar.get('distilbert_only_correct')}
- McNemar exact two-sided p-value: {fmt(mcnemar.get('p_value'))}
- Paired bootstrap iterations: {bootstrap.get('iterations')}
- Accuracy delta 95% CI: {bootstrap.get('accuracy_delta', {}).get('ci_95_lower')} to {bootstrap.get('accuracy_delta', {}).get('ci_95_upper')}
- Macro-F1 delta 95% CI: {bootstrap.get('macro_f1_delta', {}).get('ci_95_lower')} to {bootstrap.get('macro_f1_delta', {}).get('ci_95_upper')}

The paired tests quantify differences on this particular held-out test set. They do
not prove that the same ranking will hold on real customer-support traffic.

## Near-duplicate / potential leakage audit

- Exact normalized cross-split overlaps: {audit.get('exact_normalized_cross_split_overlap_count')}
- Lexical candidate rows: {audit.get('lexical', {}).get('candidate_rows')}
- Semantic candidate rows: {audit.get('semantic', {}).get('candidate_rows')}
- Same-intent semantic candidates: {audit.get('semantic', {}).get('same_intent_candidates')}
- Different-intent semantic candidates: {audit.get('semantic', {}).get('different_intent_candidates')}
- Semantic model revision: `{audit.get('semantic_model_revision')}`
- Manual review status: **{audit.get('manual_review_status')}**

Candidate files contain split names, row numbers, labels and similarity scores,
not raw instruction text. Use the row numbers to inspect the local split CSVs.
Do not automatically delete candidates or describe them as confirmed leakage.

## Local inference benchmark

### CPU comparison

{benchmark_table(cpu_rows)}

### DistilBERT GPU comparison

{benchmark_table(distil_gpu)}

Benchmark environment: {benchmark_meta.get('platform')}; PyTorch {benchmark_meta.get('torch_version')}; CUDA runtime {benchmark_meta.get('cuda_runtime')}; GPU {benchmark_meta.get('gpu_name')}.

Timing includes tokenization and model inference. GPU timings synchronize CUDA.
This is a local single-process benchmark, not a production API/load test. It does
not include network, request queueing, serialization or concurrent traffic.

## Model-selection considerations

**TF-IDF + Logistic Regression**

- Lightweight CPU-only pipeline and small artifact footprint.
- Strong baseline performance on this dataset.
- Likely simpler and cheaper to deploy and scale.
- Does not provide transformer contextual representations.

**DistilBERT**

- Higher recorded test metrics on this split.
- Requires a substantially larger model artifact and more compute/memory.
- GPU may improve throughput but cannot be assumed available in deployment.
- Its very high score must be interpreted in light of the synthetic/hybrid dataset
  and the pending manual review of semantic-near-duplicate candidates.

## Current decision

**No production winner is declared by this generated report.** Before selecting a
model, manually inspect `near_duplicate_pairs.csv` (especially high-similarity
cross-intent candidates), review per-intent performance, compare CPU p95 and memory,
and confirm the target deployment environment's resource constraints.

Potential outcomes include DistilBERT primary, TF-IDF primary, DistilBERT with a
TF-IDF fallback, or retaining both as selectable model options. The final choice
must be recorded by a human reviewer after the audit and deployment constraints
are understood.

## Limitations

- Bitext is a publisher-described synthetic/hybrid dataset, not verified production
  ticket history.
- Similarity thresholds are candidate-generation thresholds, not validated
  leakage boundaries.
- Manual candidate review remains pending.
- Confidence calibration has not been evaluated.
- The benchmark is local and single-process; production API latency is not measured.
- Entity extraction and ticket-priority decisions are outside these classifiers.

## Evidence files

- `reports/model_comparison/integrity_check.json`
- `reports/model_comparison/comparative_metrics.json`
- `reports/model_comparison/comparative_metrics.csv`
- `reports/model_comparison/per_class_comparison.csv`
- `reports/model_comparison/paired_error_analysis.csv`
- `reports/model_comparison/statistical_comparison.json`
- `reports/model_comparison/near_duplicate_summary.json`
- `reports/model_comparison/near_duplicate_pairs.csv`
- `reports/model_comparison/benchmark_results.csv`
- `reports/model_comparison/benchmark_metadata.json`
"""

    DOC_PATH.parent.mkdir(parents=True, exist_ok=True)
    DOC_PATH.write_text(report, encoding="utf-8")
    summary = {
        "status": "review_pending",
        "production_model_selected": None,
        "test_rows": comparison["test_rows"],
        "tfidf_macro_f1": left["macro_f1"],
        "distilbert_macro_f1": right["macro_f1"],
        "exact_normalized_cross_split_overlaps": audit["exact_normalized_cross_split_overlap_count"],
        "lexical_candidate_rows": audit["lexical"]["candidate_rows"],
        "semantic_candidate_rows": audit["semantic"]["candidate_rows"],
        "documentation": str(DOC_PATH.relative_to(ROOT)),
    }
    (REPORT_DIR / "model_selection_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    try:
        run()
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(1)
