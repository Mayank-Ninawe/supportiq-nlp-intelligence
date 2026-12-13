#!/usr/bin/env python3
"""Reproducible, paired comparison of SupportIQ TF-IDF and DistilBERT outputs.

This script evaluates the already-saved held-out test predictions. It does not
train, tune, or modify either model.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
import random
import runpy
import sys
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import binomtest
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support

ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = ROOT / "reports" / "model_comparison"
TFIDF_REPORT = ROOT / "reports" / "model_evaluation"
DISTIL_REPORT = ROOT / "reports" / "model_evaluation_distilbert"
DATA_DIR = ROOT / "data" / "processed"
RAW_DIR = ROOT / "data" / "raw"


def read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError(f"Expected JSON object: {path}")
    return value


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_directory(path: Path) -> str:
    """Match the directory-hash implementation used by Phase 9 exactly."""
    digest = hashlib.sha256()
    files = sorted(item for item in path.rglob("*") if item.is_file())
    for file_path in files:
        relative = file_path.relative_to(path).as_posix().encode("utf-8")
        digest.update(relative)
        with file_path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    return digest.hexdigest()


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def parse_bool(value: str, *, field: str) -> bool:
    normalized = value.strip().casefold()
    if normalized in {"true", "1", "yes"}:
        return True
    if normalized in {"false", "0", "no"}:
        return False
    raise ValueError(f"Invalid boolean in {field}: {value!r}")


def verify_integrity() -> dict[str, Any]:
    tfidf_meta = read_json(TFIDF_REPORT / "model_metadata.json")
    distil_meta = read_json(DISTIL_REPORT / "model_metadata.json")
    manifest_path = DATA_DIR / "dataset_manifest.json"
    manifest = read_json(manifest_path)

    raw_filename = manifest.get("raw_filename")
    if not raw_filename:
        raise ValueError("dataset_manifest.json does not contain raw_filename")
    raw_path = RAW_DIR / raw_filename
    tfidf_artifact = ROOT / "ml" / "artifacts" / "tfidf_logreg_baseline.joblib"
    distil_artifact = ROOT / "ml" / "artifacts" / "distilbert_intent_classifier"

    required = [raw_path, manifest_path, tfidf_artifact,
                distil_artifact / "config.json", distil_artifact / "model.safetensors"]
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        raise FileNotFoundError("Missing required Phase 10 inputs:\n" + "\n".join(missing))

    checks: list[dict[str, Any]] = []

    def add_check(name: str, actual: str, expected: str) -> None:
        checks.append({"name": name, "actual": actual, "expected": expected,
                       "passed": actual == expected})
        if actual != expected:
            raise ValueError(f"Integrity check failed: {name}\nactual={actual}\nexpected={expected}")

    add_check("raw_dataset_sha256", sha256_file(raw_path), tfidf_meta["raw_dataset_sha256"])
    add_check("raw_dataset_sha256_distilbert", sha256_file(raw_path), distil_meta["raw_dataset_sha256"])
    add_check("dataset_manifest_sha256", sha256_file(manifest_path), distil_meta["dataset_manifest_sha256"])
    add_check("tfidf_artifact_sha256", sha256_file(tfidf_artifact), tfidf_meta["artifact_sha256"])
    # Reuse the exact Phase 9 directory-hash function rather than duplicating
    # its serialization convention in a second implementation.
    phase9_namespace = runpy.run_path(
        str(ROOT / "ml" / "scripts" / "train_distilbert.py"),
        run_name="supportiq_phase10_integrity_check",
    )
    phase9_hash_function = phase9_namespace.get("sha256_directory")
    if not callable(phase9_hash_function):
        raise RuntimeError("Could not load Phase 9 sha256_directory function")
    distil_hash = phase9_hash_function(distil_artifact)
    add_check("distilbert_artifact_directory_sha256", distil_hash, distil_meta["artifact_sha256"])

    split_hashes = {}
    for split in ("train", "validation", "test"):
        actual = sha256_file(DATA_DIR / f"{split}.csv")
        expected_tfidf = tfidf_meta["split_sha256"][split]
        expected_distil = distil_meta[f"{split}_split_sha256"]
        add_check(f"{split}_split_sha256_tfidf", actual, expected_tfidf)
        add_check(f"{split}_split_sha256_distilbert", actual, expected_distil)
        split_hashes[split] = actual

    if tfidf_meta.get("raw_dataset_sha256") != distil_meta.get("raw_dataset_sha256"):
        raise ValueError("Models reference different raw dataset checksums")
    if tfidf_meta.get("test_metrics", {}).get("test_rows") != distil_meta.get("test_rows"):
        raise ValueError("Model metadata reports different test row counts")

    return {
        "status": "passed",
        "checks": checks,
        "check_count": len(checks),
        "raw_dataset": str(raw_path.relative_to(ROOT)),
        "raw_dataset_sha256": sha256_file(raw_path),
        "dataset_manifest_sha256": sha256_file(manifest_path),
        "split_sha256": split_hashes,
        "tfidf_artifact_sha256": sha256_file(tfidf_artifact),
        "distilbert_artifact_sha256": distil_hash,
    }


def load_aligned_predictions() -> tuple[list[str], list[str], list[str], list[dict[str, str]]]:
    tfidf_rows = load_csv(TFIDF_REPORT / "test_predictions.csv")
    distil_rows = load_csv(DISTIL_REPORT / "test_predictions.csv")
    test_rows = load_csv(DATA_DIR / "test.csv")

    if not (len(tfidf_rows) == len(distil_rows) == len(test_rows)):
        raise ValueError("Test prediction counts do not match processed test.csv")

    required_columns = {"test_row_number", "actual_intent", "predicted_intent", "correct"}
    for model_name, rows in (("TF-IDF", tfidf_rows), ("DistilBERT", distil_rows)):
        if not rows or not required_columns.issubset(rows[0]):
            raise ValueError(f"Unexpected {model_name} prediction CSV schema")

    actual: list[str] = []
    tfidf_pred: list[str] = []
    distil_pred: list[str] = []
    errors: list[dict[str, str]] = []

    for index, (source, left, right) in enumerate(zip(test_rows, tfidf_rows, distil_rows), start=1):
        if left["test_row_number"].strip() != str(index) or right["test_row_number"].strip() != str(index):
            raise ValueError(f"Prediction row index mismatch at test row {index}")
        expected_actual = source["intent"]
        if left["actual_intent"] != expected_actual or right["actual_intent"] != expected_actual:
            raise ValueError(f"Actual-label alignment mismatch at test row {index}")
        for model_name, row in (("TF-IDF", left), ("DistilBERT", right)):
            recorded_correct = parse_bool(row["correct"], field=f"{model_name}.correct row {index}")
            calculated_correct = row["predicted_intent"] == expected_actual
            if recorded_correct != calculated_correct:
                raise ValueError(f"Recorded correctness mismatch for {model_name}, row {index}")
        actual.append(expected_actual)
        tfidf_pred.append(left["predicted_intent"])
        distil_pred.append(right["predicted_intent"])
        if left["predicted_intent"] != expected_actual or right["predicted_intent"] != expected_actual:
            errors.append({
                "test_row_number": str(index),
                "actual_intent": expected_actual,
                "tfidf_predicted_intent": left["predicted_intent"],
                "distilbert_predicted_intent": right["predicted_intent"],
                "tfidf_correct": str(left["predicted_intent"] == expected_actual).lower(),
                "distilbert_correct": str(right["predicted_intent"] == expected_actual).lower(),
                "error_pattern": (
                    "both_wrong" if left["predicted_intent"] != expected_actual and right["predicted_intent"] != expected_actual
                    else "tfidf_only_wrong" if left["predicted_intent"] != expected_actual
                    else "distilbert_only_wrong"
                ),
            })
    return actual, tfidf_pred, distil_pred, errors


def calculate_metrics(actual: list[str], predicted: list[str], labels: list[str]) -> dict[str, Any]:
    precision, recall, f1, support = precision_recall_fscore_support(
        actual, predicted, labels=labels, zero_division=0
    )
    weighted = precision_recall_fscore_support(
        actual, predicted, labels=labels, average="weighted", zero_division=0
    )
    return {
        "accuracy": float(np.mean(np.asarray(actual) == np.asarray(predicted))),
        "macro_precision": float(np.mean(precision)),
        "macro_recall": float(np.mean(recall)),
        "macro_f1": float(np.mean(f1)),
        "weighted_precision": float(weighted[0]),
        "weighted_recall": float(weighted[1]),
        "weighted_f1": float(weighted[2]),
        "test_rows": len(actual),
        "intent_classes": len(labels),
        "per_class": {
            label: {
                "precision": float(precision[i]),
                "recall": float(recall[i]),
                "f1": float(f1[i]),
                "support": int(support[i]),
            }
            for i, label in enumerate(labels)
        },
    }


def paired_bootstrap(
    actual: list[str], tfidf_pred: list[str], distil_pred: list[str],
    labels: list[str], iterations: int = 2000, seed: int = 42,
) -> dict[str, Any]:
    """Paired row bootstrap; reports DistilBERT minus TF-IDF metric deltas."""
    y = np.asarray(actual, dtype=object)
    left = np.asarray(tfidf_pred, dtype=object)
    right = np.asarray(distil_pred, dtype=object)
    n = len(y)
    rng = np.random.default_rng(seed)
    accuracy_delta = np.empty(iterations, dtype=np.float64)
    macro_f1_delta = np.empty(iterations, dtype=np.float64)
    label_ids = np.arange(len(labels))
    mapping = {label: index for index, label in enumerate(labels)}
    y_id = np.fromiter((mapping[value] for value in y), dtype=np.int64, count=n)
    left_id = np.fromiter((mapping[value] for value in left), dtype=np.int64, count=n)
    right_id = np.fromiter((mapping[value] for value in right), dtype=np.int64, count=n)

    for iteration in range(iterations):
        sample = rng.integers(0, n, size=n)
        y_s = y_id[sample]
        l_s = left_id[sample]
        r_s = right_id[sample]
        accuracy_delta[iteration] = np.mean(r_s == y_s) - np.mean(l_s == y_s)
        _, _, left_f1, _ = precision_recall_fscore_support(
            y_s, l_s, labels=label_ids, average="macro", zero_division=0
        )
        _, _, right_f1, _ = precision_recall_fscore_support(
            y_s, r_s, labels=label_ids, average="macro", zero_division=0
        )
        macro_f1_delta[iteration] = right_f1 - left_f1

    def summarize(values: np.ndarray) -> dict[str, float]:
        return {
            "mean_delta": float(np.mean(values)),
            "ci_95_lower": float(np.percentile(values, 2.5)),
            "ci_95_upper": float(np.percentile(values, 97.5)),
        }

    return {
        "method": "paired nonparametric row bootstrap",
        "iterations": iterations,
        "seed": seed,
        "delta_direction": "DistilBERT minus TF-IDF",
        "accuracy_delta": summarize(accuracy_delta),
        "macro_f1_delta": summarize(macro_f1_delta),
    }


def write_confusion(path: Path, actual: list[str], predicted: list[str], labels: list[str]) -> None:
    matrix = confusion_matrix(actual, predicted, labels=labels)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["actual_intent"] + labels)
        for label, values in zip(labels, matrix):
            writer.writerow([label] + [int(value) for value in values])


def run(iterations: int) -> dict[str, Any]:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    integrity = verify_integrity()
    actual, tfidf_pred, distil_pred, errors = load_aligned_predictions()
    labels = sorted(set(actual))
    if len(labels) != 27:
        raise ValueError(f"Expected 27 actual intent classes; found {len(labels)}")

    tfidf_metrics = calculate_metrics(actual, tfidf_pred, labels)
    distil_metrics = calculate_metrics(actual, distil_pred, labels)
    left_correct = np.asarray(actual) == np.asarray(tfidf_pred)
    right_correct = np.asarray(actual) == np.asarray(distil_pred)
    tfidf_only_correct = int(np.sum(left_correct & ~right_correct))
    distil_only_correct = int(np.sum(~left_correct & right_correct))
    discordant = tfidf_only_correct + distil_only_correct
    mcnemar_p = float(binomtest(distil_only_correct, discordant, p=0.5).pvalue) if discordant else 1.0

    comparison = {
        "dataset": "Bitext synthetic/hybrid customer-support dataset",
        "test_rows": len(actual),
        "intent_classes": len(labels),
        "test_split_sha256": integrity["split_sha256"]["test"],
        "models": {"tfidf_logistic_regression": tfidf_metrics,
                   "distilbert": distil_metrics},
        "delta_distilbert_minus_tfidf": {
            key: distil_metrics[key] - tfidf_metrics[key]
            for key in ("accuracy", "macro_precision", "macro_recall", "macro_f1", "weighted_precision", "weighted_recall", "weighted_f1")
        },
        "limitations": [
            "The test set is evaluation-only and was not used to tune either model.",
            "The dataset is synthetic/hybrid and is not verified historical production ticket data.",
            "Semantic near-duplicate analysis is handled by the separate Phase 10 audit.",
        ],
    }
    statistical = {
        "mcnemar_exact_two_sided": {
            "method": "exact binomial test on discordant paired outcomes",
            "tfidf_only_correct": tfidf_only_correct,
            "distilbert_only_correct": distil_only_correct,
            "discordant_pairs": discordant,
            "p_value": mcnemar_p,
            "alpha": 0.05,
            "statistically_significant_at_alpha": bool(mcnemar_p < 0.05),
            "interpretation": "Tests whether the two models have equal error probability on paired test examples; it does not establish real-world generalization.",
        },
        "paired_bootstrap": paired_bootstrap(actual, tfidf_pred, distil_pred, labels, iterations),
    }

    with (REPORT_DIR / "comparative_metrics.json").open("w", encoding="utf-8") as handle:
        json.dump(comparison, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    with (REPORT_DIR / "statistical_comparison.json").open("w", encoding="utf-8") as handle:
        json.dump(statistical, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    with (REPORT_DIR / "integrity_check.json").open("w", encoding="utf-8") as handle:
        json.dump(integrity, handle, indent=2, ensure_ascii=False)
        handle.write("\n")

    metric_fields = ["accuracy", "macro_precision", "macro_recall", "macro_f1",
                     "weighted_precision", "weighted_recall", "weighted_f1", "test_rows", "intent_classes"]
    with (REPORT_DIR / "comparative_metrics.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["model"] + metric_fields)
        writer.writeheader()
        for name, metrics in (("TF-IDF + Logistic Regression", tfidf_metrics), ("DistilBERT", distil_metrics)):
            writer.writerow({"model": name, **{key: metrics[key] for key in metric_fields}})

    with (REPORT_DIR / "per_class_comparison.csv").open("w", encoding="utf-8", newline="") as handle:
        fields = ["intent", "support", "tfidf_precision", "tfidf_recall", "tfidf_f1",
                  "distilbert_precision", "distilbert_recall", "distilbert_f1",
                  "delta_f1_distilbert_minus_tfidf"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for label in labels:
            left = tfidf_metrics["per_class"][label]
            right = distil_metrics["per_class"][label]
            writer.writerow({
                "intent": label, "support": left["support"],
                "tfidf_precision": left["precision"], "tfidf_recall": left["recall"], "tfidf_f1": left["f1"],
                "distilbert_precision": right["precision"], "distilbert_recall": right["recall"], "distilbert_f1": right["f1"],
                "delta_f1_distilbert_minus_tfidf": right["f1"] - left["f1"],
            })

    with (REPORT_DIR / "paired_error_analysis.csv").open("w", encoding="utf-8", newline="") as handle:
        fields = ["test_row_number", "actual_intent", "tfidf_predicted_intent", "distilbert_predicted_intent",
                  "tfidf_correct", "distilbert_correct", "error_pattern"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(errors)

    write_confusion(REPORT_DIR / "tfidf_confusion_matrix.csv", actual, tfidf_pred, labels)
    write_confusion(REPORT_DIR / "distilbert_confusion_matrix.csv", actual, distil_pred, labels)

    result = {
        "status": "passed",
        "test_rows": len(actual),
        "intent_classes": len(labels),
        "integrity_checks": integrity["check_count"],
        "tfidf_accuracy": tfidf_metrics["accuracy"],
        "distilbert_accuracy": distil_metrics["accuracy"],
        "tfidf_macro_f1": tfidf_metrics["macro_f1"],
        "distilbert_macro_f1": distil_metrics["macro_f1"],
        "paired_error_rows": len(errors),
        "mcnemar_p_value": mcnemar_p,
        "reports_directory": str(REPORT_DIR),
    }
    print(json.dumps(result, indent=2))
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap-iterations", type=int, default=2000)
    args = parser.parse_args()
    if args.bootstrap_iterations < 100:
        parser.error("Use at least 100 bootstrap iterations; recommended default is 2000.")
    try:
        run(args.bootstrap_iterations)
    except Exception as exc:  # emit a concise failure for PowerShell
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
