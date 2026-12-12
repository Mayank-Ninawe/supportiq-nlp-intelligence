from __future__ import annotations

import argparse
import csv
import gc
import hashlib
import json
import os
import platform
import random
import shutil
import sys
import time
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import sklearn
import torch
from huggingface_hub import HfApi
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
)
from torch.utils.data import DataLoader, Dataset
from transformers import AutoModelForSequenceClassification, AutoTokenizer
import transformers


ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data" / "processed"
ARTIFACT_ROOT = ROOT / "ml" / "artifacts"
ARTIFACT_DIR = ARTIFACT_ROOT / "distilbert_intent_classifier"
REPORT_DIR = ROOT / "reports" / "model_evaluation_distilbert"
DOCS_DIR = ROOT / "docs" / "ml"
MANIFEST_PATH = DATA_DIR / "dataset_manifest.json"
BASE_MODEL_ID = "distilbert/distilbert-base-uncased"
DEFAULT_MAX_LENGTH = 128


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_directory(path: Path) -> str:
    digest = hashlib.sha256()
    for file_path in sorted(item for item in path.rglob("*") if item.is_file()):
        relative = file_path.relative_to(path).as_posix().encode("utf-8")
        digest.update(relative)
        digest.update(b"\0")
        with file_path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(value, handle, indent=2, ensure_ascii=False, sort_keys=True)
        handle.write("\n")


def write_csv(path: Path, fields: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def load_split(path: Path, split_name: str) -> tuple[list[str], list[str]]:
    if not path.exists():
        raise FileNotFoundError(f"Missing {split_name} CSV: {path}")

    texts: list[str] = []
    labels: list[str] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or not {"instruction", "intent"}.issubset(reader.fieldnames):
            raise ValueError(f"{split_name} CSV must contain instruction and intent columns.")
        for line_number, row in enumerate(reader, start=2):
            text = (row.get("instruction") or "").strip()
            label = (row.get("intent") or "").strip()
            if not text or not label:
                raise ValueError(f"Empty instruction or intent in {split_name}, line {line_number}.")
            texts.append(text)
            labels.append(label)
    if not texts:
        raise ValueError(f"{split_name} split is empty.")
    return texts, labels


def normalize_for_overlap(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def validate_no_exact_overlap(split_texts: dict[str, list[str]]) -> None:
    normalized_sets: dict[str, set[str]] = {}
    for name, texts in split_texts.items():
        normalized = [normalize_for_overlap(text) for text in texts]
        if len(normalized) != len(set(normalized)):
            raise ValueError(f"Exact normalized duplicate exists within {name} split.")
        normalized_sets[name] = set(normalized)

    names = list(normalized_sets)
    for index, first in enumerate(names):
        for second in names[index + 1:]:
            overlap = normalized_sets[first] & normalized_sets[second]
            if overlap:
                raise ValueError(
                    f"Exact duplicate leakage between {first} and {second}: {len(overlap)} rows."
                )


def load_and_validate_data() -> tuple[dict[str, tuple[list[str], list[str]]], dict[str, Any], list[str]]:
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError("Phase 7 dataset manifest is missing.")

    with MANIFEST_PATH.open("r", encoding="utf-8") as handle:
        manifest = json.load(handle)

    split_files = {
        "train": DATA_DIR / "train.csv",
        "validation": DATA_DIR / "validation.csv",
        "test": DATA_DIR / "test.csv",
    }
    splits = {name: load_split(path, name) for name, path in split_files.items()}

    for name, (texts, labels) in splits.items():
        expected_rows = int(manifest["split_row_counts"][name])
        if len(texts) != expected_rows:
            raise ValueError(f"{name} row count {len(texts)} differs from manifest {expected_rows}.")
        observed = dict(sorted(Counter(labels).items()))
        expected = manifest["intent_distribution_by_split"][name]
        if observed != expected:
            raise ValueError(f"{name} intent distribution differs from Phase 7 manifest.")

    train_labels = set(splits["train"][1])
    if len(train_labels) != int(manifest["unique_intents"]):
        raise ValueError("Train split does not contain all manifest intent classes.")
    for name in ("validation", "test"):
        if set(splits[name][1]) != train_labels:
            raise ValueError(f"{name} split class set differs from train.")

    validate_no_exact_overlap({name: values[0] for name, values in splits.items()})

    raw_path = ROOT / "data" / "raw" / manifest["raw_filename"]
    if not raw_path.exists():
        raise FileNotFoundError("Raw dataset file required for checksum verification is missing.")
    if sha256_file(raw_path) != manifest["raw_sha256"]:
        raise ValueError("Raw dataset SHA256 differs from Phase 7 manifest.")

    labels = sorted(train_labels)
    return splits, manifest, labels


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    if hasattr(torch.backends, "cudnn"):
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False


class EncodedTextDataset(Dataset):
    def __init__(self, texts: list[str], labels: list[str], tokenizer: Any,
                 label_to_id: dict[str, int], max_length: int) -> None:
        if len(texts) != len(labels):
            raise ValueError("Text and label lengths differ.")
        self.encodings = tokenizer(
            texts,
            truncation=True,
            max_length=max_length,
            padding=False,
            add_special_tokens=True,
        )
        self.labels = [label_to_id[label] for label in labels]

    def __len__(self) -> int:
        return len(self.labels)

    def __getitem__(self, index: int) -> dict[str, Any]:
        return {
            "input_ids": self.encodings["input_ids"][index],
            "attention_mask": self.encodings["attention_mask"][index],
            "labels": self.labels[index],
        }


def make_collator(tokenizer: Any):
    def collate(features: list[dict[str, Any]]) -> dict[str, torch.Tensor]:
        labels = torch.tensor([item["labels"] for item in features], dtype=torch.long)
        token_features = [
            {key: value for key, value in item.items() if key != "labels"}
            for item in features
        ]
        batch = tokenizer.pad(token_features, padding=True, return_tensors="pt")
        batch["labels"] = labels
        return batch
    return collate


def calculate_metrics(actual: list[int], predicted: list[int], label_ids: list[int]) -> dict[str, float]:
    precision, recall, macro_f1, _ = precision_recall_fscore_support(
        actual, predicted, labels=label_ids, average="macro", zero_division=0
    )
    weighted_f1 = f1_score(
        actual, predicted, labels=label_ids, average="weighted", zero_division=0
    )
    return {
        "accuracy": round(float(accuracy_score(actual, predicted)), 6),
        "macro_precision": round(float(precision), 6),
        "macro_recall": round(float(recall), 6),
        "macro_f1": round(float(macro_f1), 6),
        "weighted_f1": round(float(weighted_f1), 6),
    }


def evaluate(model: torch.nn.Module, loader: DataLoader, device: torch.device,
             label_ids: list[int]) -> tuple[dict[str, float], list[int], list[int], float, float]:
    model.eval()
    losses: list[float] = []
    actual: list[int] = []
    predicted: list[int] = []

    start = time.perf_counter()
    with torch.inference_mode():
        for batch in loader:
            batch = {key: value.to(device) for key, value in batch.items()}
            outputs = model(**batch)
            losses.append(float(outputs.loss.detach().cpu().item()))
            batch_predictions = outputs.logits.argmax(dim=-1)
            actual.extend(batch["labels"].detach().cpu().tolist())
            predicted.extend(batch_predictions.detach().cpu().tolist())
    elapsed = time.perf_counter() - start

    if not actual:
        raise ValueError("Evaluation loader returned no rows.")
    metrics = calculate_metrics(actual, predicted, label_ids)
    metrics["loss"] = round(float(np.mean(losses)), 6)
    latency_ms = elapsed * 1000.0 / len(actual)
    return metrics, actual, predicted, elapsed, latency_ms


def train_one_epoch(model: torch.nn.Module, loader: DataLoader,
                    optimizer: torch.optim.Optimizer,
                    scheduler: torch.optim.lr_scheduler.LRScheduler,
                    device: torch.device) -> float:
    model.train()
    total_loss = 0.0
    total_rows = 0

    for batch in loader:
        batch = {key: value.to(device) for key, value in batch.items()}
        optimizer.zero_grad(set_to_none=True)
        outputs = model(**batch)
        loss = outputs.loss
        if not torch.isfinite(loss):
            raise RuntimeError("Non-finite training loss detected.")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()
        scheduler.step()

        batch_size = int(batch["labels"].shape[0])
        total_loss += float(loss.detach().cpu().item()) * batch_size
        total_rows += batch_size

    return total_loss / max(1, total_rows)


def write_evaluation_reports(actual: list[int], predicted: list[int],
                             labels: list[str], report_dir: Path) -> None:
    label_ids = list(range(len(labels)))
    report = classification_report(
        actual,
        predicted,
        labels=label_ids,
        target_names=labels,
        output_dict=True,
        zero_division=0,
    )

    per_class = []
    for label in labels:
        metrics = report[label]
        per_class.append({
            "intent": label,
            "precision": round(float(metrics["precision"]), 6),
            "recall": round(float(metrics["recall"]), 6),
            "f1_score": round(float(metrics["f1-score"]), 6),
            "support": int(metrics["support"]),
        })
    write_csv(report_dir / "per_class_metrics.csv",
              ["intent", "precision", "recall", "f1_score", "support"], per_class)

    matrix = confusion_matrix(actual, predicted, labels=label_ids)
    fields = ["actual_intent"] + [f"predicted_{label}" for label in labels]
    matrix_rows = []
    confusion_pairs = []
    for row_index, actual_label in enumerate(labels):
        row: dict[str, Any] = {"actual_intent": actual_label}
        for column_index, predicted_label in enumerate(labels):
            count = int(matrix[row_index, column_index])
            row[f"predicted_{predicted_label}"] = count
            if count and actual_label != predicted_label:
                confusion_pairs.append({
                    "actual_intent": actual_label,
                    "predicted_intent": predicted_label,
                    "count": count,
                })
        matrix_rows.append(row)
    write_csv(report_dir / "confusion_matrix.csv", fields, matrix_rows)
    confusion_pairs.sort(key=lambda item: item["count"], reverse=True)
    write_csv(report_dir / "top_confusions.csv",
              ["actual_intent", "predicted_intent", "count"], confusion_pairs[:30])

    prediction_rows = []
    for index, (true_id, predicted_id) in enumerate(zip(actual, predicted), start=1):
        prediction_rows.append({
            "test_row_number": index,
            "actual_intent": labels[true_id],
            "predicted_intent": labels[predicted_id],
            "correct": true_id == predicted_id,
        })
    write_csv(report_dir / "test_predictions.csv",
              ["test_row_number", "actual_intent", "predicted_intent", "correct"],
              prediction_rows)


def build_model(revision: str, labels: list[str], label_to_id: dict[str, int]):
    id_to_label = {index: label for index, label in enumerate(labels)}
    return AutoModelForSequenceClassification.from_pretrained(
        BASE_MODEL_ID,
        revision=revision,
        num_labels=len(labels),
        id2label=id_to_label,
        label2id=label_to_id,
        problem_type="single_label_classification",
        ignore_mismatched_sizes=True,
    )


def write_model_card(path: Path, metadata: dict[str, Any]) -> None:
    config = metadata["training_config"]
    validation = metadata["best_validation_metrics"]
    test = metadata["test_metrics"]
    content = f"""# SupportIQ — DistilBERT Intent Classifier

## Model

- Base checkpoint: `{metadata['base_model_id']}`
- Resolved Hub revision: `{metadata['base_model_revision']}`
- Architecture: DistilBERT sequence classification
- Task: 27-class customer-support intent classification
- Input: `instruction`
- Target: `intent`

The classifier head was initialized for 27 classes and fine-tuned on the SupportIQ prepared dataset.

The train split was used for epoch selection with validation Macro F1. A fresh pretrained initialization was then refitted on train plus validation for the selected number of epochs. The test split was not tokenized for training decisions and was evaluated once after the refit.

## Training configuration

- Epoch limit: {config['epochs']}
- Selected epoch: {metadata['best_epoch']}
- Batch size: {config['batch_size']}
- Learning rate: {config['learning_rate']}
- Weight decay: {config['weight_decay']}
- Maximum sequence length: {config['max_length']}
- Optimizer: AdamW
- Scheduler: linear decay with warmup
- Random seed: {config['seed']}
- Device: {metadata['device']}
- Training split rows: {metadata['train_rows']}

## Validation checkpoint selection

The model checkpoint was selected using validation Macro F1. The test split was not used for training, checkpoint selection or hyperparameter decisions.

- Validation accuracy: {validation['accuracy']}
- Validation Macro F1: {validation['macro_f1']}

## Final test metrics

- Accuracy: {test['accuracy']}
- Macro Precision: {test['macro_precision']}
- Macro Recall: {test['macro_recall']}
- Macro F1: {test['macro_f1']}
- Weighted F1: {test['weighted_f1']}
- Test rows: {test['test_rows']}
- Batch-averaged prediction latency: {test['prediction_latency_ms_per_sample']} ms/sample

Latency is measured over the test batch on the recorded device and is not a single-request production benchmark.

## Data provenance and limitations

- Source: Bitext synthetic/hybrid customer-support dataset.
- Raw dataset SHA256: `{metadata['raw_dataset_sha256']}`
- Phase 7 manifest SHA256: `{metadata['dataset_manifest_sha256']}`
- Exact normalized duplicate separation: verified.
- Semantic near-duplicate analysis: not performed.
- The data is not verified historical production customer-ticket data.
- Confidence calibration has not been evaluated.
- Entity extraction and ticket-priority assignment are outside this model's scope.

## Reproducibility

- Python: {metadata['python_version']}
- PyTorch: {metadata['torch_version']}
- Transformers: {metadata['transformers_version']}
- scikit-learn: {metadata['sklearn_version']}
- Model artifact directory SHA256: `{metadata['artifact_sha256']}`

## Local artifact

`ml/artifacts/distilbert_intent_classifier/`

The local model directory is excluded from Git. Load only trusted model files and use a compatible recorded environment.
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def run_train(args: argparse.Namespace) -> None:
    ARTIFACT_ROOT.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    if ARTIFACT_DIR.exists() and not args.overwrite:
        raise FileExistsError(
            f"Model artifact already exists: {ARTIFACT_DIR}. Inspect it or use --overwrite intentionally."
        )

    splits, manifest, labels = load_and_validate_data()
    train_texts, train_labels = splits["train"]
    validation_texts, validation_labels = splits["validation"]
    test_texts, test_labels = splits["test"]

    seed = args.seed
    set_seed(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device.type == "cuda":
        device_name = torch.cuda.get_device_name(0)
        cuda_memory_gb = round(torch.cuda.get_device_properties(0).total_memory / (1024 ** 3), 2)
    else:
        device_name = platform.processor() or "CPU"
        cuda_memory_gb = None

    print("\nSUPPORTIQ DISTILBERT FINE-TUNING")
    print("================================")
    print(f"Base model: {BASE_MODEL_ID}")
    print(f"Train rows: {len(train_texts):,}")
    print(f"Validation rows: {len(validation_texts):,}")
    print(f"Test rows: {len(test_texts):,}")
    print(f"Classes: {len(labels)}")
    print(f"Device: {device} ({device_name})")
    if cuda_memory_gb is not None:
        print(f"GPU memory: {cuda_memory_gb} GB")
    print(f"Batch size: {args.batch_size}; epochs: {args.epochs}; max length: {args.max_length}")
    print("Exact duplicate overlap check: PASSED")
    print("Test split reserved until final evaluation.")

    print("\nResolving pinned model revision from Hugging Face Hub...")
    model_revision = HfApi().model_info(BASE_MODEL_ID).sha
    if not model_revision:
        raise RuntimeError("Could not resolve a fixed Hugging Face model revision.")
    print(f"Pinned model revision: {model_revision}")

    tokenizer = AutoTokenizer.from_pretrained(
        BASE_MODEL_ID,
        revision=model_revision,
        use_fast=True,
    )

    label_to_id = {label: index for index, label in enumerate(labels)}
    label_ids = list(range(len(labels)))

    # Measure the number of records that would be truncated at the chosen length.
    truncation_counts: dict[str, int] = {}
    for split_name, texts in (
        ("train", train_texts),
        ("validation", validation_texts),
    ):
        untruncated = tokenizer(texts, truncation=False, add_special_tokens=True)["input_ids"]
        truncation_counts[split_name] = sum(len(ids) > args.max_length for ids in untruncated)

    if truncation_counts["train"] or truncation_counts["validation"]:
        print(f"WARNING: sequences longer than max_length={args.max_length}: {truncation_counts}")

    train_dataset = EncodedTextDataset(
        train_texts, train_labels, tokenizer, label_to_id, args.max_length
    )
    validation_dataset = EncodedTextDataset(
        validation_texts, validation_labels, tokenizer, label_to_id, args.max_length
    )
    collator = make_collator(tokenizer)
    generator = torch.Generator()
    generator.manual_seed(seed)
    loader_options = {
        "batch_size": args.batch_size,
        "num_workers": 0,
        "pin_memory": device.type == "cuda",
        "collate_fn": collator,
    }
    train_loader = DataLoader(
        train_dataset, shuffle=True, generator=generator, **loader_options
    )
    validation_loader = DataLoader(
        validation_dataset, shuffle=False, **loader_options
    )
    model = build_model(model_revision, labels, label_to_id).to(device)
    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=args.learning_rate,
        weight_decay=args.weight_decay,
    )

    total_steps = len(train_loader) * args.epochs
    warmup_steps = int(total_steps * args.warmup_ratio)

    def lr_lambda(current_step: int) -> float:
        if warmup_steps > 0 and current_step < warmup_steps:
            return float(current_step + 1) / float(warmup_steps)
        remaining = total_steps - current_step
        decay_steps = max(1, total_steps - warmup_steps)
        return max(0.0, float(remaining) / float(decay_steps))

    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lr_lambda)

    best_macro_f1 = -1.0
    best_epoch = 0
    epochs_without_improvement = 0
    history: list[dict[str, Any]] = []
    training_start = time.perf_counter()

    for epoch in range(1, args.epochs + 1):
        epoch_start = time.perf_counter()
        train_loss = train_one_epoch(
            model, train_loader, optimizer, scheduler, device
        )
        val_metrics, _, _, val_seconds, val_latency = evaluate(
            model, validation_loader, device, label_ids
        )
        epoch_seconds = time.perf_counter() - epoch_start
        improved = val_metrics["macro_f1"] > best_macro_f1 + 1e-8

        history.append({
            "epoch": epoch,
            "train_loss": round(train_loss, 6),
            "validation_loss": val_metrics["loss"],
            "validation_accuracy": val_metrics["accuracy"],
            "validation_macro_precision": val_metrics["macro_precision"],
            "validation_macro_recall": val_metrics["macro_recall"],
            "validation_macro_f1": val_metrics["macro_f1"],
            "validation_weighted_f1": val_metrics["weighted_f1"],
            "validation_prediction_seconds": round(val_seconds, 4),
            "validation_latency_ms_per_sample": round(val_latency, 6),
            "epoch_seconds": round(epoch_seconds, 3),
            "learning_rate_next_step": optimizer.param_groups[0]["lr"],
            "selected_epoch": improved,
        })

        print(f"\nEpoch {epoch}/{args.epochs}")
        print(f"Train loss: {train_loss:.6f}")
        print(f"Validation loss: {val_metrics['loss']:.6f}")
        print(f"Validation accuracy: {val_metrics['accuracy']:.6f}")
        print(f"Validation Macro F1: {val_metrics['macro_f1']:.6f}")
        print(f"Epoch time: {epoch_seconds:.2f}s")

        if improved:
            best_macro_f1 = val_metrics["macro_f1"]
            best_epoch = epoch
            epochs_without_improvement = 0
            print("Validation Macro F1 improved; selected epoch updated.")
        else:
            epochs_without_improvement += 1
            print(f"No improvement for {epochs_without_improvement} epoch(s).")

        if epochs_without_improvement >= args.patience:
            print("Early stopping triggered by validation Macro F1.")
            break

    selection_training_seconds = time.perf_counter() - training_start
    write_csv(
        REPORT_DIR / "training_history.csv",
        [
            "epoch", "train_loss", "validation_loss", "validation_accuracy",
            "validation_macro_precision", "validation_macro_recall",
            "validation_macro_f1", "validation_weighted_f1",
            "validation_prediction_seconds", "validation_latency_ms_per_sample",
            "epoch_seconds", "learning_rate_next_step", "selected_epoch",
        ],
        history,
    )

    if best_epoch < 1:
        raise RuntimeError("No valid validation-selected epoch was found.")

    best_validation_metrics = next(
        {
            "accuracy": row["validation_accuracy"],
            "macro_precision": row["validation_macro_precision"],
            "macro_recall": row["validation_macro_recall"],
            "macro_f1": row["validation_macro_f1"],
            "weighted_f1": row["validation_weighted_f1"],
            "loss": row["validation_loss"],
        }
        for row in history if row["epoch"] == best_epoch
    )

    # Refit a fresh model on train + validation for the selected epoch count.
    # This matches the TF-IDF baseline's final-fit data usage. The test split
    # remains untouched until the single final evaluation below.
    print("\nRefitting a fresh DistilBERT model on train + validation...")
    del model, optimizer, scheduler, train_loader, train_dataset
    gc.collect()
    if device.type == "cuda":
        torch.cuda.empty_cache()

    set_seed(seed)
    final_train_texts = train_texts + validation_texts
    final_train_labels = train_labels + validation_labels
    final_dataset = EncodedTextDataset(
        final_train_texts, final_train_labels, tokenizer, label_to_id, args.max_length
    )
    final_generator = torch.Generator()
    final_generator.manual_seed(seed)
    final_loader = DataLoader(
        final_dataset,
        shuffle=True,
        generator=final_generator,
        **loader_options,
    )

    model = build_model(model_revision, labels, label_to_id).to(device)
    final_optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=args.learning_rate,
        weight_decay=args.weight_decay,
    )
    final_total_steps = len(final_loader) * best_epoch
    final_warmup_steps = int(final_total_steps * args.warmup_ratio)

    def final_lr_lambda(current_step: int) -> float:
        if final_warmup_steps > 0 and current_step < final_warmup_steps:
            return float(current_step + 1) / float(final_warmup_steps)
        remaining = final_total_steps - current_step
        decay_steps = max(1, final_total_steps - final_warmup_steps)
        return max(0.0, float(remaining) / float(decay_steps))

    final_scheduler = torch.optim.lr_scheduler.LambdaLR(
        final_optimizer, final_lr_lambda
    )
    final_refit_start = time.perf_counter()
    for refit_epoch in range(1, best_epoch + 1):
        refit_loss = train_one_epoch(
            model, final_loader, final_optimizer, final_scheduler, device
        )
        print(
            f"Final refit epoch {refit_epoch}/{best_epoch} "
            f"(train + validation) loss: {refit_loss:.6f}"
        )
    final_refit_seconds = time.perf_counter() - final_refit_start
    training_seconds = selection_training_seconds + final_refit_seconds

    # Tokenize and evaluate the untouched test split only after model selection/refit.
    test_dataset = EncodedTextDataset(
        test_texts, test_labels, tokenizer, label_to_id, args.max_length
    )
    test_loader = DataLoader(test_dataset, shuffle=False, **loader_options)

    print("\nRunning final holdout test evaluation exactly once...")
    test_metrics, actual, predicted, test_seconds, latency_ms = evaluate(
        model, test_loader, device, label_ids
    )
    test_metrics["test_rows"] = len(test_texts)
    test_metrics["intent_classes"] = len(labels)
    test_metrics["prediction_total_seconds"] = round(test_seconds, 6)
    test_metrics["prediction_latency_ms_per_sample"] = round(latency_ms, 6)

    staging_dir = ARTIFACT_ROOT / ".distilbert_intent_classifier.staging"
    if staging_dir.exists():
        shutil.rmtree(staging_dir)
    staging_dir.mkdir(parents=True)

    model.save_pretrained(staging_dir, safe_serialization=True)
    tokenizer.save_pretrained(staging_dir)
    write_json(staging_dir / "label_mapping.json", {
        "label_to_id": label_to_id,
        "id_to_label": {str(index): label for index, label in enumerate(labels)},
    })

    if ARTIFACT_DIR.exists():
        if not args.overwrite:
            raise FileExistsError(f"Artifact directory already exists: {ARTIFACT_DIR}")
        shutil.rmtree(ARTIFACT_DIR)
    staging_dir.replace(ARTIFACT_DIR)
    artifact_hash = sha256_directory(ARTIFACT_DIR)
    write_evaluation_reports(actual, predicted, labels, REPORT_DIR)

    test_metrics_path = REPORT_DIR / "test_metrics.json"
    with test_metrics_path.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(test_metrics, handle, indent=2, sort_keys=True)
        handle.write("\n")

    manifest_hash = sha256_file(MANIFEST_PATH)
    raw_path = ROOT / "data" / "raw" / manifest["raw_filename"]
    raw_hash = sha256_file(raw_path)

    metadata = {
        "created_at_utc": utc_now(),
        "model_name": "DistilBERT customer-support intent classifier",
        "base_model_id": BASE_MODEL_ID,
        "base_model_revision": model_revision,
        "task": "27-class intent classification",
        "input_column": "instruction",
        "target_column": "intent",
        "labels": labels,
        "label_to_id": label_to_id,
        "train_rows": len(final_train_texts),
        "selection_train_rows": len(train_texts),
        "validation_rows": len(validation_texts),
        "test_rows": len(test_texts),
        "best_epoch": best_epoch,
        "epochs_completed": len(history),
        "training_config": {
            "seed": seed,
            "epochs": args.epochs,
            "batch_size": args.batch_size,
            "learning_rate": args.learning_rate,
            "weight_decay": args.weight_decay,
            "warmup_ratio": args.warmup_ratio,
            "max_length": args.max_length,
            "patience": args.patience,
            "optimizer": "AdamW",
            "scheduler": "linear_with_warmup",
            "gradient_clip_norm": 1.0,
        },
        "device": str(device),
        "device_name": device_name,
        "cuda_memory_gb": cuda_memory_gb,
        "selection_training_seconds": round(selection_training_seconds, 3),
        "final_refit_seconds": round(final_refit_seconds, 3),
        "training_seconds": round(training_seconds, 3),
        "final_fit_rows": len(final_train_texts),
        "final_refit_epochs": best_epoch,
        "final_fit_protocol": "Fresh pretrained initialization refit on train + validation for best validation-selected epoch count.",
        "sequence_truncation_counts": truncation_counts,
        "best_validation_metrics": best_validation_metrics,
        "test_metrics": test_metrics,
        "test_evaluation_protocol": (
            "Train split used for gradient updates. Validation Macro F1 selected the best epoch. "
            "A fresh pretrained model was initialized and refit on train + validation for the selected epoch count. The held-out test split was evaluated once after refitting."
        ),
        "raw_dataset_sha256": raw_hash,
        "dataset_manifest_sha256": manifest_hash,
        "train_split_sha256": sha256_file(DATA_DIR / "train.csv"),
        "validation_split_sha256": sha256_file(DATA_DIR / "validation.csv"),
        "test_split_sha256": sha256_file(DATA_DIR / "test.csv"),
        "exact_duplicate_leakage_check": "passed",
        "semantic_near_duplicate_check": "not_performed",
        "confidence_calibration": "not_evaluated",
        "torch_version": torch.__version__,
        "transformers_version": transformers.__version__,
        "sklearn_version": sklearn.__version__,
        "numpy_version": np.__version__,
        "python_version": sys.version,
        "platform": platform.platform(),
        "artifact_directory": "ml/artifacts/distilbert_intent_classifier",
        "artifact_sha256": artifact_hash,
        "artifact_is_local_only": True,
    }
    write_json(REPORT_DIR / "model_metadata.json", metadata)
    write_model_card(DOCS_DIR / "DISTILBERT_MODEL_CARD.md", metadata)

    print("\n========================================")
    print("DISTILBERT TRAINING COMPLETE")
    print("========================================")
    print(f"Best epoch: {best_epoch}")
    print("Final test metrics:")
    for key, value in test_metrics.items():
        print(f"{key}: {value}")
    print(f"\nModel directory: {ARTIFACT_DIR}")
    print(f"Model SHA256: {artifact_hash}")
    print(f"Evaluation reports: {REPORT_DIR}")
    print("The model has NOT been registered with the FastAPI inference endpoint.")


def run_smoke_test(text: str) -> None:
    if not ARTIFACT_DIR.exists():
        raise FileNotFoundError("Local DistilBERT artifact not found. Train the model first.")
    tokenizer = AutoTokenizer.from_pretrained(ARTIFACT_DIR, local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(
        ARTIFACT_DIR, local_files_only=True
    )
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    model.eval()
    inputs = tokenizer(
        text,
        return_tensors="pt",
        truncation=True,
        max_length=128,
    )
    inputs = {key: value.to(device) for key, value in inputs.items()}
    with torch.inference_mode():
        logits = model(**inputs).logits
    predicted_id = int(logits.argmax(dim=-1).item())
    predicted_label = model.config.id2label.get(
        predicted_id,
        model.config.id2label.get(str(predicted_id), str(predicted_id)),
    )
    print(f"Input: {text}")
    print(f"Predicted intent: {predicted_label}")
    print(f"Classes: {model.config.num_labels}")
    print(f"Device: {device}")
    print("DISTILBERT LOAD AND INFERENCE: PASS")
    print("No calibrated confidence score is reported.")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="SupportIQ DistilBERT fine-tuning and evaluation."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    train_parser = subparsers.add_parser("train", help="Fine-tune and evaluate DistilBERT.")
    train_parser.add_argument("--seed", type=int, default=42)
    train_parser.add_argument("--epochs", type=int, default=3)
    train_parser.add_argument("--batch-size", type=int, default=8)
    train_parser.add_argument("--max-length", type=int, default=128)
    train_parser.add_argument("--learning-rate", type=float, default=2e-5)
    train_parser.add_argument("--weight-decay", type=float, default=0.01)
    train_parser.add_argument("--warmup-ratio", type=float, default=0.10)
    train_parser.add_argument("--patience", type=int, default=2)
    train_parser.add_argument("--overwrite", action="store_true")

    smoke_parser = subparsers.add_parser("smoke-test", help="Load saved model and run one local prediction.")
    smoke_parser.add_argument(
        "--text",
        default="I need help tracking my order",
        help="Input text for a local prediction smoke test.",
    )

    args = parser.parse_args()
    try:
        if args.command == "train":
            if args.epochs < 1 or args.batch_size < 1 or args.max_length < 8:
                raise ValueError("Epochs, batch size and max length must be positive and sensible.")
            if args.learning_rate <= 0 or args.weight_decay < 0:
                raise ValueError("Learning rate must be positive and weight decay non-negative.")
            if not 0 <= args.warmup_ratio < 1:
                raise ValueError("Warmup ratio must be in [0, 1).")
            if args.patience < 1:
                raise ValueError("Patience must be at least 1.")
            run_train(args)
        else:
            run_smoke_test(args.text)
        return 0
    except torch.cuda.OutOfMemoryError as error:
        print(
            "CUDA out of memory. Retry with --batch-size 4, or use the CPU build. "
            "No successful model artifact is claimed.\n" + str(error),
            file=sys.stderr,
        )
        return 1
    except Exception as error:
        print(f"PHASE 9 FAILED: {type(error).__name__}: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
