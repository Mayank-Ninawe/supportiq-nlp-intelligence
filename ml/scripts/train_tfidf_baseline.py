
from __future__ import annotations

import argparse
import csv
import gc
import hashlib
import json
import platform
import sys
import time
import unicodedata
import warnings

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import sklearn

from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
)
from sklearn.pipeline import Pipeline


# =========================================================
# PROJECT CONFIGURATION
# =========================================================

ROOT = Path(__file__).resolve().parents[2]

DATA_DIRECTORY = ROOT / "data" / "processed"
ARTIFACT_DIRECTORY = ROOT / "ml" / "artifacts"
REPORT_DIRECTORY = ROOT / "reports" / "model_evaluation"
DOCUMENTATION_DIRECTORY = ROOT / "docs" / "ml"

MANIFEST_PATH = DATA_DIRECTORY / "dataset_manifest.json"

MODEL_PATH = ARTIFACT_DIRECTORY / "tfidf_logreg_baseline.joblib"

CLASSIFICATION_LABELS = ("instruction", "intent")

DEFAULT_SEED = 42
DEFAULT_MAX_FEATURES = 100_000
DEFAULT_MAX_ITER = 2500

C_VALUES = (0.5, 1.0, 2.0, 4.0)

NGRAM_OPTIONS = (
    (1, 1),
    (1, 2),
)


# =========================================================
# FILE AND DATA UTILITIES
# =========================================================

def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", encoding="utf-8", newline="\n") as file:
        json.dump(
            payload,
            file,
            indent=2,
            ensure_ascii=False,
            sort_keys=True,
        )
        file.write("\n")


def write_csv(
    path: Path,
    fieldnames: list[str],
    rows: list[dict[str, Any]],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
            extrasaction="ignore",
        )

        writer.writeheader()
        writer.writerows(rows)


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def load_split(
    path: Path,
    split_name: str,
) -> tuple[list[str], list[str]]:
    if not path.exists():
        raise FileNotFoundError(
            f"Missing {split_name} dataset: {path}"
        )

    texts: list[str] = []
    labels: list[str] = []

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError(f"{split_name} CSV has no header.")

        missing_columns = [
            column
            for column in CLASSIFICATION_LABELS
            if column not in reader.fieldnames
        ]

        if missing_columns:
            raise ValueError(
                f"{split_name} CSV is missing columns: "
                f"{missing_columns}"
            )

        for row_number, row in enumerate(reader, start=2):
            text = (row.get("instruction") or "").strip()
            label = (row.get("intent") or "").strip()

            if not text or not label:
                raise ValueError(
                    f"Empty instruction or intent in {split_name}, "
                    f"CSV line {row_number}."
                )

            texts.append(text)
            labels.append(label)

    if not texts:
        raise ValueError(f"{split_name} dataset is empty.")

    return texts, labels


# =========================================================
# EXACT DUPLICATE LEAKAGE VALIDATION
# =========================================================

def normalize_instruction_for_overlap(text: str) -> str:
    """
    Must match the normalization used by Phase 7.

    This function detects exact normalized overlaps only.
    It does not claim semantic or fuzzy duplicate detection.
    """

    normalized = unicodedata.normalize("NFKC", text)
    normalized = normalized.casefold()

    return " ".join(normalized.split())


def validate_no_cross_split_duplicates(
    split_texts: dict[str, list[str]],
) -> None:
    normalized_sets: dict[str, set[str]] = {}

    for split_name, texts in split_texts.items():
        normalized = [
            normalize_instruction_for_overlap(text)
            for text in texts
        ]

        if len(normalized) != len(set(normalized)):
            raise ValueError(
                f"Exact normalized duplicates exist within {split_name}."
            )

        normalized_sets[split_name] = set(normalized)

    split_names = list(normalized_sets)

    for index, first_name in enumerate(split_names):
        for second_name in split_names[index + 1:]:
            overlap = (
                normalized_sets[first_name]
                & normalized_sets[second_name]
            )

            if overlap:
                raise ValueError(
                    "Exact duplicate leakage detected between "
                    f"{first_name} and {second_name}: "
                    f"{len(overlap)} overlapping instructions."
                )


def verify_dataset_integrity(
    manifest: dict[str, Any],
    splits: dict[str, tuple[list[str], list[str]]],
) -> list[str]:
    split_names = ("train", "validation", "test")

    if len(splits["train"][0]) != manifest["split_row_counts"]["train"]:
        raise ValueError("Train row count differs from manifest.")

    if len(splits["validation"][0]) != manifest["split_row_counts"]["validation"]:
        raise ValueError("Validation row count differs from manifest.")

    if len(splits["test"][0]) != manifest["split_row_counts"]["test"]:
        raise ValueError("Test row count differs from manifest.")

    class_sets = {
        name: set(splits[name][1])
        for name in split_names
    }

    train_classes = class_sets["train"]

    if len(train_classes) != manifest["unique_intents"]:
        raise ValueError("Unexpected number of train intent classes.")

    for name in ("validation", "test"):
        if class_sets[name] != train_classes:
            raise ValueError(
                f"{name} does not contain the same intent classes as train."
            )

    actual_split_distributions = {}

    for name in split_names:
        labels = splits[name][1]

        actual_distribution = dict(sorted(Counter(labels).items()))

        expected_distribution = (
            manifest["intent_distribution_by_split"][name]
        )

        if actual_distribution != expected_distribution:
            raise ValueError(
                f"{name} intent distribution differs from manifest."
            )

        actual_split_distributions[name] = actual_distribution

    short_message_count = sum(
        len(text) < 12
        for name in split_names
        for text in splits[name][0]
    )

    expected_short_count = manifest.get(
        "short_instruction_rows_retained"
    )

    if (
        expected_short_count is not None
        and short_message_count != expected_short_count
    ):
        raise ValueError(
            "Short-message count does not match dataset manifest."
        )

    validate_no_cross_split_duplicates(
        {
            name: splits[name][0]
            for name in split_names
        }
    )

    return sorted(train_classes)


# =========================================================
# TF-IDF + LOGISTIC REGRESSION
# =========================================================

def build_pipeline(
    C: float,
    ngram_range: tuple[int, int],
    max_features: int,
    max_iter: int,
    seed: int,
) -> Pipeline:
    vectorizer = TfidfVectorizer(
        lowercase=True,
        strip_accents="unicode",
        ngram_range=ngram_range,
        min_df=1,
        max_features=max_features,
        sublinear_tf=True,
    )

    classifier = LogisticRegression(
        C=C,
        solver="lbfgs",
        max_iter=max_iter,
        random_state=seed,
        class_weight=None,
    )

    return Pipeline(
        steps=[
            ("tfidf", vectorizer),
            ("classifier", classifier),
        ]
    )


# =========================================================
# METRICS
# =========================================================

def calculate_metrics(
    actual: list[str],
    predicted: list[str],
    labels: list[str],
) -> dict[str, float]:
    macro_precision, macro_recall, macro_f1, _ = (
        precision_recall_fscore_support(
            actual,
            predicted,
            labels=labels,
            average="macro",
            zero_division=0,
        )
    )

    weighted_f1 = f1_score(
        actual,
        predicted,
        labels=labels,
        average="weighted",
        zero_division=0,
    )

    accuracy = accuracy_score(actual, predicted)

    return {
        "accuracy": round(float(accuracy), 6),
        "macro_precision": round(float(macro_precision), 6),
        "macro_recall": round(float(macro_recall), 6),
        "macro_f1": round(float(macro_f1), 6),
        "weighted_f1": round(float(weighted_f1), 6),
    }


# =========================================================
# HYPERPARAMETER SELECTION
# =========================================================

def tune_on_validation(
    train_texts: list[str],
    train_labels: list[str],
    validation_texts: list[str],
    validation_labels: list[str],
    labels: list[str],
    max_features: int,
    max_iter: int,
    seed: int,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:

    candidates: list[dict[str, Any]] = []
    successful_candidates: list[dict[str, Any]] = []

    total_candidates = len(C_VALUES) * len(NGRAM_OPTIONS)
    current_candidate = 0

    for ngram_range in NGRAM_OPTIONS:
        for C in C_VALUES:
            current_candidate += 1

            candidate_id = (
                f"word_{ngram_range[1]}gram_C_{C:g}"
            )

            print(
                f"\n[{current_candidate}/{total_candidates}] "
                f"Training {candidate_id}"
            )

            pipeline = build_pipeline(
                C=C,
                ngram_range=ngram_range,
                max_features=max_features,
                max_iter=max_iter,
                seed=seed,
            )

            fit_start = time.perf_counter()
            convergence_messages: list[str] = []

            try:
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always", ConvergenceWarning)

                    pipeline.fit(train_texts, train_labels)

                fit_seconds = time.perf_counter() - fit_start

                for warning_item in caught:
                    if issubclass(
                        warning_item.category,
                        ConvergenceWarning,
                    ):
                        convergence_messages.append(
                            str(warning_item.message)
                        )

                convergence_ok = not convergence_messages

                prediction_start = time.perf_counter()

                predictions = pipeline.predict(validation_texts)

                prediction_seconds = (
                    time.perf_counter() - prediction_start
                )

                latency_ms = (
                    prediction_seconds
                    * 1000
                    / len(validation_texts)
                )

                metrics = calculate_metrics(
                    validation_labels,
                    predictions.tolist(),
                    labels,
                )

                result = {
                    "candidate_id": candidate_id,
                    "ngram_range": (
                        f"{ngram_range[0]}-{ngram_range[1]}"
                    ),
                    "C": C,
                    "max_features": max_features,
                    "max_iter": max_iter,
                    "fit_seconds": round(fit_seconds, 3),
                    "validation_latency_ms_per_sample": round(
                        latency_ms, 5
                    ),
                    **metrics,
                    "convergence_ok": convergence_ok,
                    "convergence_warning": " | ".join(
                        convergence_messages
                    ),
                    "error": "",
                }

                candidates.append(result)

                print(
                    f"Validation Macro F1: "
                    f"{metrics['macro_f1']:.6f}"
                )
                print(
                    f"Validation Accuracy: "
                    f"{metrics['accuracy']:.6f}"
                )
                print(
                    f"Fit time: {fit_seconds:.2f} seconds"
                )

                if convergence_ok:
                    successful_candidates.append({
                        "result": result,
                        "C": C,
                        "ngram_range": ngram_range,
                    })

            except Exception as error:
                fit_seconds = time.perf_counter() - fit_start

                result = {
                    "candidate_id": candidate_id,
                    "ngram_range": (
                        f"{ngram_range[0]}-{ngram_range[1]}"
                    ),
                    "C": C,
                    "max_features": max_features,
                    "max_iter": max_iter,
                    "fit_seconds": round(fit_seconds, 3),
                    "validation_latency_ms_per_sample": "",
                    "accuracy": "",
                    "macro_precision": "",
                    "macro_recall": "",
                    "macro_f1": "",
                    "weighted_f1": "",
                    "convergence_ok": False,
                    "convergence_warning": "",
                    "error": f"{type(error).__name__}: {error}",
                }

                candidates.append(result)

                print(f"Candidate failed: {error}")

            finally:
                del pipeline
                gc.collect()

    if not successful_candidates:
        raise RuntimeError(
            "No candidate converged successfully. "
            "Inspect candidate results and convergence messages. "
            "Consider increasing --max-iter."
        )

    best = max(
        successful_candidates,
        key=lambda item: (
            item["result"]["macro_f1"],
            item["result"]["accuracy"],
            -item["result"]["validation_latency_ms_per_sample"],
            -item["C"],
            -item["ngram_range"][1],
        ),
    )

    return best, candidates


# =========================================================
# EVALUATION REPORTS
# =========================================================

def save_classification_reports(
    actual: list[str],
    predicted: list[str],
    labels: list[str],
) -> None:

    report = classification_report(
        actual,
        predicted,
        labels=labels,
        output_dict=True,
        zero_division=0,
    )

    per_class_rows = []

    for label in labels:
        values = report[label]

        per_class_rows.append({
            "intent": label,
            "precision": round(values["precision"], 6),
            "recall": round(values["recall"], 6),
            "f1_score": round(values["f1-score"], 6),
            "support": int(values["support"]),
        })

    write_csv(
        REPORT_DIRECTORY / "per_class_metrics.csv",
        [
            "intent",
            "precision",
            "recall",
            "f1_score",
            "support",
        ],
        per_class_rows,
    )

    summary_rows = []

    for name in ("macro avg", "weighted avg"):
        values = report[name]

        summary_rows.append({
            "intent": name,
            "precision": round(values["precision"], 6),
            "recall": round(values["recall"], 6),
            "f1_score": round(values["f1-score"], 6),
            "support": int(values["support"]),
        })

    summary_rows.append({
        "intent": "accuracy",
        "precision": "",
        "recall": "",
        "f1_score": round(report["accuracy"], 6),
        "support": len(actual),
    })

    write_csv(
        REPORT_DIRECTORY / "classification_summary.csv",
        ["intent", "precision", "recall", "f1_score", "support"],
        summary_rows,
    )


def save_confusion_matrix(
    actual: list[str],
    predicted: list[str],
    labels: list[str],
) -> None:

    matrix = confusion_matrix(
        actual,
        predicted,
        labels=labels,
    )

    fields = ["actual_intent"] + [
        f"predicted_{label}"
        for label in labels
    ]

    rows = []

    for row_index, actual_label in enumerate(labels):
        row = {"actual_intent": actual_label}

        for column_index, predicted_label in enumerate(labels):
            row[f"predicted_{predicted_label}"] = int(
                matrix[row_index, column_index]
            )

        rows.append(row)

    write_csv(
        REPORT_DIRECTORY / "confusion_matrix.csv",
        fields,
        rows,
    )

    confusion_pairs = []

    for actual_index, actual_label in enumerate(labels):
        for predicted_index, predicted_label in enumerate(labels):
            count = int(matrix[actual_index, predicted_index])

            if count > 0 and actual_label != predicted_label:
                confusion_pairs.append({
                    "actual_intent": actual_label,
                    "predicted_intent": predicted_label,
                    "count": count,
                })

    confusion_pairs.sort(
        key=lambda item: item["count"],
        reverse=True,
    )

    write_csv(
        REPORT_DIRECTORY / "top_confusions.csv",
        ["actual_intent", "predicted_intent", "count"],
        confusion_pairs[:20],
    )


def save_test_predictions(
    actual: list[str],
    predicted: list[str],
) -> None:

    rows = [
        {
            "test_row_number": index,
            "actual_intent": true_label,
            "predicted_intent": predicted_label,
            "correct": true_label == predicted_label,
        }
        for index, (true_label, predicted_label) in enumerate(
            zip(actual, predicted),
            start=1,
        )
    ]

    # Customer message text is deliberately not copied into this report.
    write_csv(
        REPORT_DIRECTORY / "test_predictions.csv",
        [
            "test_row_number",
            "actual_intent",
            "predicted_intent",
            "correct",
        ],
        rows,
    )


# =========================================================
# MODEL CARD
# =========================================================

def write_model_card(metadata: dict[str, Any]) -> None:
    validation = metadata["validation_metrics"]
    test = metadata["test_metrics"]
    config = metadata["selected_configuration"]

    content = f"""# SupportIQ — TF-IDF + Logistic Regression Baseline

## Model identity

- Model: TF-IDF + Logistic Regression
- Task: 27-class customer-support intent classification
- Input field: `instruction`
- Target field: `intent`
- Dataset: Bitext synthetic/hybrid customer-support dataset

## Selected configuration

- Word n-gram range: {config["ngram_range"]}
- Regularization C: {config["C"]}
- Maximum vocabulary features: {config["max_features"]}
- Maximum solver iterations: {config["max_iter"]}
- Solver: lbfgs
- Class weighting: none

## Selection methodology

Eight candidate configurations were trained on the training split.

Validation Macro F1 was the primary selection metric. Validation accuracy was the tie-breaker.

The selected pipeline was refitted on training plus validation data. The test set was reserved for final evaluation after model selection.

## Validation metrics

- Accuracy: {validation["accuracy"]}
- Macro Precision: {validation["macro_precision"]}
- Macro Recall: {validation["macro_recall"]}
- Macro F1: {validation["macro_f1"]}
- Weighted F1: {validation["weighted_f1"]}

## Final test metrics

- Accuracy: {test["accuracy"]}
- Macro Precision: {test["macro_precision"]}
- Macro Recall: {test["macro_recall"]}
- Macro F1: {test["macro_f1"]}
- Weighted F1: {test["weighted_f1"]}

## Latency

- Test prediction latency: {test["prediction_latency_ms_per_sample"]} ms/sample
- Total test prediction time: {test["prediction_total_seconds"]} seconds

Latency is hardware and environment dependent. It is not a production serving benchmark.

## Reproducibility

- Seed: {metadata["model_random_seed"]}
- scikit-learn: {metadata["scikit_learn_version"]}
- Python: {metadata["python_version"]}
- Raw dataset SHA256: `{metadata["raw_dataset_sha256"]}`

## Limitations

- The source dataset is synthetic/hybrid and is not verified production ticket history.
- Exact normalized duplicate leakage was checked.
- Semantic near-duplicate leakage remains untested.
- This is an intent classifier only.
- Entity extraction and priority assignment are not performed by this model.
- Evaluation does not establish production performance.
- Model confidence calibration has not been evaluated.

## Artifact

Local artifact:

`ml/artifacts/tfidf_logreg_baseline.joblib`

The artifact is excluded from Git. Load only trusted artifacts using a compatible environment and the recorded scikit-learn version.
"""

    path = DOCUMENTATION_DIRECTORY / "TFIDF_BASELINE_MODEL_CARD.md"

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


# =========================================================
# MAIN TRAINING PROCEDURE
# =========================================================

def run_training(
    seed: int,
    max_features: int,
    max_iter: int,
    overwrite: bool,
) -> None:

    ARTIFACT_DIRECTORY.mkdir(parents=True, exist_ok=True)
    REPORT_DIRECTORY.mkdir(parents=True, exist_ok=True)
    DOCUMENTATION_DIRECTORY.mkdir(parents=True, exist_ok=True)

    output_files = [
        MODEL_PATH,
        REPORT_DIRECTORY / "validation_candidate_results.csv",
        REPORT_DIRECTORY / "test_metrics.json",
        REPORT_DIRECTORY / "per_class_metrics.csv",
        REPORT_DIRECTORY / "classification_summary.csv",
        REPORT_DIRECTORY / "confusion_matrix.csv",
        REPORT_DIRECTORY / "top_confusions.csv",
        REPORT_DIRECTORY / "test_predictions.csv",
        REPORT_DIRECTORY / "model_metadata.json",
        DOCUMENTATION_DIRECTORY / "TFIDF_BASELINE_MODEL_CARD.md",
    ]

    existing_outputs = [
        path for path in output_files
        if path.exists()
    ]

    if existing_outputs and not overwrite:
        raise FileExistsError(
            "Phase 8 outputs already exist. Inspect them before rerunning. "
            "Use --overwrite only when you intentionally want to replace "
            "the model and evaluation reports."
        )

    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(
            "Dataset manifest missing. Complete Phase 7 first."
        )

    manifest = load_json(MANIFEST_PATH)

    split_paths = {
        "train": DATA_DIRECTORY / "train.csv",
        "validation": DATA_DIRECTORY / "validation.csv",
        "test": DATA_DIRECTORY / "test.csv",
    }

    splits = {
        name: load_split(path, name)
        for name, path in split_paths.items()
    }

    labels = verify_dataset_integrity(
        manifest,
        splits,
    )

    raw_path = (
        ROOT / "data" / "raw" / manifest["raw_filename"]
    )

    if not raw_path.exists():
        raise FileNotFoundError(
            "Original raw CSV is missing. Its recorded checksum "
            "cannot be independently verified."
        )

    current_raw_hash = sha256_file(raw_path)

    if current_raw_hash != manifest["raw_sha256"]:
        raise ValueError(
            "Raw source checksum differs from dataset manifest."
        )

    train_texts, train_labels = splits["train"]
    validation_texts, validation_labels = splits["validation"]

    print("\nSUPPORTIQ TF-IDF BASELINE")
    print("=========================")
    print(f"Train rows: {len(train_texts):,}")
    print(f"Validation rows: {len(validation_texts):,}")
    print(f"Intent classes: {len(labels)}")
    print(f"Model seed: {seed}")
    print(f"Maximum features: {max_features}")
    print(f"Maximum iterations: {max_iter}")
    print("Exact duplicate leakage validation: PASSED")

    # -----------------------------------------------------
    # Tune on TRAIN and VALIDATION only.
    # Test labels are not used in candidate selection.
    # -----------------------------------------------------

    best, candidate_results = tune_on_validation(
        train_texts=train_texts,
        train_labels=train_labels,
        validation_texts=validation_texts,
        validation_labels=validation_labels,
        labels=labels,
        max_features=max_features,
        max_iter=max_iter,
        seed=seed,
    )

    candidate_results.sort(
        key=lambda row: (
            row["macro_f1"] if row["macro_f1"] != "" else -1,
            row["accuracy"] if row["accuracy"] != "" else -1,
        ),
        reverse=True,
    )

    write_csv(
        REPORT_DIRECTORY / "validation_candidate_results.csv",
        [
            "candidate_id",
            "ngram_range",
            "C",
            "max_features",
            "max_iter",
            "fit_seconds",
            "validation_latency_ms_per_sample",
            "accuracy",
            "macro_precision",
            "macro_recall",
            "macro_f1",
            "weighted_f1",
            "convergence_ok",
            "convergence_warning",
            "error",
        ],
        candidate_results,
    )

    best_result = best["result"]

    selected_configuration = {
        "ngram_range": list(best["ngram_range"]),
        "C": best["C"],
        "max_features": max_features,
        "max_iter": max_iter,
        "solver": "lbfgs",
        "class_weight": None,
    }

    validation_metrics = {
        metric: best_result[metric]
        for metric in (
            "accuracy",
            "macro_precision",
            "macro_recall",
            "macro_f1",
            "weighted_f1",
        )
    }

    print("\nSELECTED CONFIGURATION")
    print("----------------------")
    print(json.dumps(selected_configuration, indent=2))
    print("\nBest validation metrics:")
    print(json.dumps(validation_metrics, indent=2))

    # -----------------------------------------------------
    # Refit selected configuration on TRAIN + VALIDATION.
    # -----------------------------------------------------

    final_train_texts = train_texts + validation_texts
    final_train_labels = train_labels + validation_labels

    final_model = build_pipeline(
        C=best["C"],
        ngram_range=best["ngram_range"],
        max_features=max_features,
        max_iter=max_iter,
        seed=seed,
    )

    print("\nRefitting selected model on train + validation...")

    final_fit_start = time.perf_counter()

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", ConvergenceWarning)

        final_model.fit(
            final_train_texts,
            final_train_labels,
        )

    final_fit_seconds = time.perf_counter() - final_fit_start

    final_convergence_warnings = [
        str(item.message)
        for item in caught
        if issubclass(item.category, ConvergenceWarning)
    ]

    if final_convergence_warnings:
        raise RuntimeError(
            "Final refit did not converge. Increase --max-iter and "
            "inspect the convergence messages: "
            f"{final_convergence_warnings}"
        )

    # -----------------------------------------------------
    # FINAL TEST EVALUATION.
    # This is the only test prediction call in this run.
    # -----------------------------------------------------

    test_texts, test_labels = splits["test"]

    print("\nRunning final holdout test evaluation...")

    test_prediction_start = time.perf_counter()

    test_predictions = final_model.predict(test_texts)

    test_prediction_seconds = (
        time.perf_counter() - test_prediction_start
    )

    predicted_labels = test_predictions.tolist()

    test_metrics = calculate_metrics(
        test_labels,
        predicted_labels,
        labels,
    )

    test_metrics["prediction_total_seconds"] = round(
        test_prediction_seconds,
        6,
    )

    test_metrics["prediction_latency_ms_per_sample"] = round(
        test_prediction_seconds * 1000 / len(test_texts),
        6,
    )

    test_metrics["test_rows"] = len(test_texts)
    test_metrics["intent_classes"] = len(labels)

    # -----------------------------------------------------
    # SAVE LOCAL MODEL ARTIFACT
    # -----------------------------------------------------

    temporary_model_path = MODEL_PATH.with_name(
        MODEL_PATH.name + ".tmp"
    )

    joblib.dump(
        final_model,
        temporary_model_path,
        compress=3,
    )

    temporary_model_path.replace(MODEL_PATH)

    artifact_sha256 = sha256_file(MODEL_PATH)

    # -----------------------------------------------------
    # SAVE EVALUATION REPORTS
    # -----------------------------------------------------

    save_classification_reports(
        test_labels,
        predicted_labels,
        labels,
    )

    save_confusion_matrix(
        test_labels,
        predicted_labels,
        labels,
    )

    save_test_predictions(
        test_labels,
        predicted_labels,
    )

    write_json(
        REPORT_DIRECTORY / "test_metrics.json",
        test_metrics,
    )

    metadata = {
        "created_at_utc": utc_now(),
        "model_name": "TF-IDF + Logistic Regression",
        "task": "27-class customer-support intent classification",
        "model_random_seed": seed,
        "scikit_learn_version": sklearn.__version__,
        "joblib_version": joblib.__version__,
        "python_version": sys.version,
        "platform": platform.platform(),
        "dataset": "Bitext synthetic/hybrid customer-support dataset",
        "raw_dataset_sha256": manifest["raw_sha256"],
        "dataset_split_seed": manifest["random_seed"],
        "split_row_counts": manifest["split_row_counts"],
        "split_sha256": {
            name: sha256_file(path)
            for name, path in split_paths.items()
        },
        "input_column": "instruction",
        "target_column": "intent",
        "intent_classes": labels,
        "candidate_count": len(candidate_results),
        "candidate_selection_metric": "validation_macro_f1",
        "candidate_tie_breaker": "validation_accuracy",
        "selected_configuration": selected_configuration,
        "validation_metrics": validation_metrics,
        "final_fit_rows": len(final_train_texts),
        "final_fit_seconds": round(final_fit_seconds, 3),
        "test_metrics": test_metrics,
        "test_evaluation_protocol": (
            "Candidates fitted on train and selected using validation. "
            "Selected model refitted on train plus validation. "
            "Final test prediction executed after model selection."
        ),
        "test_row_text_saved_to_reports": False,
        "exact_duplicate_leakage_check": "passed",
        "semantic_near_duplicate_check": "not_performed",
        "artifact_path": "ml/artifacts/tfidf_logreg_baseline.joblib",
        "artifact_sha256": artifact_sha256,
        "artifact_is_local_only": True,
    }

    write_json(
        REPORT_DIRECTORY / "model_metadata.json",
        metadata,
    )

    write_model_card(metadata)

    # -----------------------------------------------------
    # FINAL SUMMARY
    # -----------------------------------------------------

    print("\n========================================")
    print("TF-IDF BASELINE TRAINING COMPLETE")
    print("========================================")

    print("\nFinal test metrics:")

    for name, value in test_metrics.items():
        print(f"{name}: {value}")

    print("\nModel artifact:")
    print(MODEL_PATH)

    print("\nEvaluation reports:")
    print(REPORT_DIRECTORY)

    print("\nModel card:")
    print(
        DOCUMENTATION_DIRECTORY
        / "TFIDF_BASELINE_MODEL_CARD.md"
    )

    print("\nNo inference API integration was performed.")
    print("No prediction or metric has been fabricated.")


# =========================================================
# CLI
# =========================================================

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Train and evaluate SupportIQ TF-IDF baseline."
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    train_parser = subparsers.add_parser(
        "train",
        help="Tune, train, evaluate and save the TF-IDF baseline.",
    )

    train_parser.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_SEED,
    )

    train_parser.add_argument(
        "--max-features",
        type=int,
        default=DEFAULT_MAX_FEATURES,
    )

    train_parser.add_argument(
        "--max-iter",
        type=int,
        default=DEFAULT_MAX_ITER,
    )

    train_parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace previous model and evaluation outputs intentionally.",
    )

    args = parser.parse_args()

    try:
        if args.command == "train":
            if args.max_features < 1:
                raise ValueError("--max-features must be positive.")

            if args.max_iter < 100:
                raise ValueError("--max-iter must be at least 100.")

            run_training(
                seed=args.seed,
                max_features=args.max_features,
                max_iter=args.max_iter,
                overwrite=args.overwrite,
            )

        return 0

    except Exception as error:
        print(
            f"\nPHASE 8 TRAINING FAILED: "
            f"{type(error).__name__}: {error}",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
