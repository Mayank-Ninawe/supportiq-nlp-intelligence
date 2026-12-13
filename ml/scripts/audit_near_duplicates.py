#!/usr/bin/env python3
"""Cross-split lexical and semantic near-duplicate candidate audit.

Candidates are for human review only. Similarity is not proof of leakage.
No dataset rows or model artifacts are changed.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data" / "processed"
REPORT_DIR = ROOT / "reports" / "model_comparison"
DISTIL_META_PATH = ROOT / "reports" / "model_evaluation_distilbert" / "model_metadata.json"
BASE_MODEL_ID = "distilbert/distilbert-base-uncased"


def read_split(name: str) -> dict[str, list[str]]:
    path = DATA_DIR / f"{name}.csv"
    if not path.exists():
        raise FileNotFoundError(f"Missing split: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if not rows or not {"instruction", "intent"}.issubset(rows[0]):
        raise ValueError(f"Unexpected schema in {path}")
    return {
        "texts": [row["instruction"] for row in rows],
        "labels": [row["intent"] for row in rows],
    }


def normalize_text(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def exact_overlap_pairs(splits: dict[str, dict[str, list[str]]]) -> list[dict[str, Any]]:
    seen: dict[str, list[tuple[str, int, str]]] = {}
    pairs: list[dict[str, Any]] = []
    for split_name in ("train", "validation", "test"):
        for index, (text, label) in enumerate(zip(splits[split_name]["texts"], splits[split_name]["labels"]), start=1):
            key = normalize_text(text)
            for previous_split, previous_index, previous_label in seen.get(key, []):
                if previous_split != split_name:
                    pairs.append({
                        "left_split": previous_split, "left_row_number": previous_index, "left_intent": previous_label,
                        "right_split": split_name, "right_row_number": index, "right_intent": label,
                        "same_intent": previous_label == label,
                    })
            seen.setdefault(key, []).append((split_name, index, label))
    return pairs


def top_candidates(
    query_matrix: Any,
    reference_matrix: Any,
    query_split: str,
    reference_split: str,
    query_labels: list[str],
    reference_labels: list[str],
    threshold: float,
    top_k: int,
    basis: str,
    batch_size: int = 128,
) -> list[dict[str, Any]]:
    """Return up to top_k above-threshold references per query row."""
    results: list[dict[str, Any]] = []
    reference_count = reference_matrix.shape[0]
    k = min(top_k, reference_count)
    for start in range(0, query_matrix.shape[0], batch_size):
        end = min(start + batch_size, query_matrix.shape[0])
        similarities = query_matrix[start:end] @ reference_matrix.T
        dense = similarities.toarray() if hasattr(similarities, "toarray") else np.asarray(similarities)
        for local_index, scores in enumerate(dense):
            if k == 0:
                continue
            candidate_indices = np.argpartition(scores, -k)[-k:]
            candidate_indices = candidate_indices[np.argsort(scores[candidate_indices])[::-1]]
            query_index = start + local_index
            for reference_index in candidate_indices:
                score = float(scores[reference_index])
                if score < threshold:
                    continue
                results.append({
                    "basis": basis,
                    "left_split": query_split,
                    "left_row_number": query_index + 1,
                    "left_intent": query_labels[query_index],
                    "right_split": reference_split,
                    "right_row_number": int(reference_index) + 1,
                    "right_intent": reference_labels[int(reference_index)],
                    "same_intent": query_labels[query_index] == reference_labels[int(reference_index)],
                    "similarity": round(score, 6),
                    "manual_review_status": "pending",
                })
    return results


def semantic_embeddings(
    texts: list[str], revision: str, device_name: str, batch_size: int, max_length: int,
    allow_download: bool,
) -> tuple[np.ndarray, str]:
    import torch
    from transformers import AutoModel, AutoTokenizer

    if device_name == "auto":
        device_name = "cuda" if torch.cuda.is_available() else "cpu"
    if device_name == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA requested but torch.cuda.is_available() is false")
    device = torch.device(device_name)
    local_only = not allow_download
    print(f"Loading base checkpoint {BASE_MODEL_ID} at revision {revision} ({device})", flush=True)
    tokenizer = AutoTokenizer.from_pretrained(
        BASE_MODEL_ID, revision=revision, local_files_only=local_only
    )
    model = AutoModel.from_pretrained(
        BASE_MODEL_ID, revision=revision, local_files_only=local_only
    ).to(device)
    model.eval()

    outputs: list[np.ndarray] = []
    with torch.inference_mode():
        for start in range(0, len(texts), batch_size):
            batch = texts[start:start + batch_size]
            encoded = tokenizer(
                batch, padding=True, truncation=True, max_length=max_length,
                return_tensors="pt",
            )
            encoded = {key: value.to(device) for key, value in encoded.items()}
            hidden = model(**encoded).last_hidden_state
            mask = encoded["attention_mask"].unsqueeze(-1).to(hidden.dtype)
            pooled = (hidden * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1)
            pooled = torch.nn.functional.normalize(pooled, p=2, dim=1)
            outputs.append(pooled.cpu().numpy().astype(np.float32, copy=False))
            completed = min(start + len(batch), len(texts))
            print(f"Embedding progress: {completed}/{len(texts)}", flush=True)

    del model, tokenizer
    if device.type == "cuda":
        torch.cuda.empty_cache()
    return np.vstack(outputs), str(device)


def semantic_top_candidates(
    query_embeddings: np.ndarray,
    reference_embeddings: np.ndarray,
    query_split: str,
    reference_split: str,
    query_labels: list[str],
    reference_labels: list[str],
    threshold: float,
    top_k: int,
    device_name: str,
    batch_size: int = 128,
) -> list[dict[str, Any]]:
    import torch

    device = torch.device(device_name)
    reference = torch.from_numpy(reference_embeddings).to(device)
    results: list[dict[str, Any]] = []
    for start in range(0, len(query_embeddings), batch_size):
        end = min(start + batch_size, len(query_embeddings))
        query = torch.from_numpy(query_embeddings[start:end]).to(device)
        scores = torch.mm(query, reference.T)
        values, indices = torch.topk(scores, k=min(top_k, scores.shape[1]), dim=1)
        values_np = values.cpu().numpy()
        indices_np = indices.cpu().numpy()
        for local_index in range(values_np.shape[0]):
            q_index = start + local_index
            for score, ref_index in zip(values_np[local_index], indices_np[local_index]):
                score = float(score)
                ref_index = int(ref_index)
                if score < threshold:
                    continue
                results.append({
                    "basis": "semantic_distilbert_base_mean_pooling",
                    "left_split": query_split,
                    "left_row_number": q_index + 1,
                    "left_intent": query_labels[q_index],
                    "right_split": reference_split,
                    "right_row_number": ref_index + 1,
                    "right_intent": reference_labels[ref_index],
                    "same_intent": query_labels[q_index] == reference_labels[ref_index],
                    "similarity": round(score, 6),
                    "manual_review_status": "pending",
                })
        print(f"Semantic comparison progress ({query_split} vs {reference_split}): {end}/{len(query_embeddings)}", flush=True)
    del reference
    return results


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def run(args: argparse.Namespace) -> dict[str, Any]:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    splits = {name: read_split(name) for name in ("train", "validation", "test")}
    total_rows = sum(len(value["texts"]) for value in splits.values())
    exact_pairs = exact_overlap_pairs(splits)
    exact_fields = ["left_split", "left_row_number", "left_intent", "right_split", "right_row_number", "right_intent", "same_intent"]
    write_csv(REPORT_DIR / "exact_normalized_cross_split_overlaps.csv", exact_pairs, exact_fields)

    # Character n-gram TF-IDF is used as a lexical candidate generator.
    all_texts = [text for name in ("train", "validation", "test") for text in splits[name]["texts"]]
    print(f"Fitting lexical character n-gram index over {len(all_texts)} rows...", flush=True)
    vectorizer = TfidfVectorizer(
        analyzer="char_wb", ngram_range=(3, 5), min_df=2, max_features=300000,
        lowercase=True, sublinear_tf=True, dtype=np.float32,
    )
    vectorizer.fit(all_texts)
    matrices = {name: vectorizer.transform(splits[name]["texts"]) for name in splits}

    pairs = [("validation", "train"), ("test", "train"), ("test", "validation")]
    lexical_rows: list[dict[str, Any]] = []
    for query_name, reference_name in pairs:
        lexical_rows.extend(top_candidates(
            matrices[query_name], matrices[reference_name], query_name, reference_name,
            splits[query_name]["labels"], splits[reference_name]["labels"],
            args.lexical_threshold, args.top_k, "lexical_char_tfidf", args.matrix_batch_size,
        ))
        print(f"Lexical candidates collected: {len(lexical_rows)}", flush=True)

    semantic_rows: list[dict[str, Any]] = []
    semantic_device = "not_run"
    if not args.lexical_only:
        metadata = json.loads(DISTIL_META_PATH.read_text(encoding="utf-8"))
        revision = metadata["base_model_revision"]
        ordered_texts = {name: splits[name]["texts"] for name in ("train", "validation", "test")}
        concatenated = ordered_texts["train"] + ordered_texts["validation"] + ordered_texts["test"]
        embeddings, semantic_device = semantic_embeddings(
            concatenated, revision, args.device, args.embedding_batch_size,
            args.max_length, args.allow_download,
        )
        offsets = {
            "train": (0, len(splits["train"]["texts"])),
            "validation": (len(splits["train"]["texts"]), len(splits["train"]["texts"]) + len(splits["validation"]["texts"])),
            "test": (len(splits["train"]["texts"]) + len(splits["validation"]["texts"]), total_rows),
        }
        embedding_map = {name: embeddings[start:end] for name, (start, end) in offsets.items()}
        for query_name, reference_name in pairs:
            semantic_rows.extend(semantic_top_candidates(
                embedding_map[query_name], embedding_map[reference_name], query_name, reference_name,
                splits[query_name]["labels"], splits[reference_name]["labels"],
                args.semantic_threshold, args.top_k, semantic_device, args.matrix_batch_size,
            ))
        del embeddings, embedding_map

    fields = ["basis", "left_split", "left_row_number", "left_intent", "right_split", "right_row_number",
              "right_intent", "same_intent", "similarity", "manual_review_status"]
    write_csv(REPORT_DIR / "near_duplicate_pairs.csv", lexical_rows + semantic_rows, fields)
    write_csv(REPORT_DIR / "lexical_near_duplicate_pairs.csv", lexical_rows, fields)
    write_csv(REPORT_DIR / "semantic_near_duplicate_pairs.csv", semantic_rows, fields)

    def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
        split_counts = Counter(f"{row['left_split']}_vs_{row['right_split']}" for row in rows)
        same_intent = sum(1 for row in rows if row["same_intent"])
        return {
            "candidate_rows": len(rows),
            "same_intent_candidates": same_intent,
            "different_intent_candidates": len(rows) - same_intent,
            "by_split_pair": dict(split_counts),
            "manual_review_required": True,
        }

    summary = {
        "status": "completed_candidate_generation",
        "dataset_rows": {name: len(splits[name]["texts"]) for name in splits},
        "total_rows": total_rows,
        "normalization": "Unicode NFKC + casefold + whitespace collapse; punctuation preserved",
        "exact_normalized_cross_split_overlap_count": len(exact_pairs),
        "lexical_method": "character n-gram TF-IDF cosine similarity (char_wb 3-5)",
        "lexical_threshold": args.lexical_threshold,
        "semantic_method": None if args.lexical_only else "pinned base DistilBERT last-hidden-state masked mean pooling + cosine similarity",
        "semantic_threshold": None if args.lexical_only else args.semantic_threshold,
        "semantic_model_revision": None if args.lexical_only else json.loads(DISTIL_META_PATH.read_text(encoding="utf-8"))["base_model_revision"],
        "semantic_device": semantic_device,
        "top_k_per_query_per_split_pair": args.top_k,
        "lexical": summarize(lexical_rows),
        "semantic": summarize(semantic_rows),
        "interpretation": [
            "Similarity candidates are screening results, not proof of leakage.",
            "All candidates require manual review before any data exclusion or retraining decision.",
            "No text content is copied into the report; row numbers refer to the local processed split CSVs.",
            "The audit does not modify datasets, model artifacts, or previous evaluation results.",
        ],
        "manual_review_status": "pending",
    }
    (REPORT_DIR / "near_duplicate_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lexical-threshold", type=float, default=0.82)
    parser.add_argument("--semantic-threshold", type=float, default=0.90)
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--matrix-batch-size", type=int, default=128)
    parser.add_argument("--embedding-batch-size", type=int, default=16)
    parser.add_argument("--max-length", type=int, default=128)
    parser.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    parser.add_argument("--allow-download", action="store_true", help="Allow downloading the pinned base model if not cached locally")
    parser.add_argument("--lexical-only", action="store_true", help="Run lexical candidate generation only; not the full semantic audit")
    args = parser.parse_args()
    if not (0.0 < args.lexical_threshold <= 1.0 and 0.0 < args.semantic_threshold <= 1.0):
        parser.error("Similarity thresholds must be in (0, 1].")
    if args.top_k < 1 or args.matrix_batch_size < 1 or args.embedding_batch_size < 1:
        parser.error("top-k and batch sizes must be positive")
    try:
        run(args)
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        if "local_files_only" in str(exc).lower() or "not found in the cached" in str(exc).lower():
            print("The pinned base checkpoint may not be cached. Re-run with --allow-download if network access is available.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
