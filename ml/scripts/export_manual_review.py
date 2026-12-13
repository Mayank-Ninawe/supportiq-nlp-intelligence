#!/usr/bin/env python3
"""Export text-bearing, prioritized cross-split similarity candidates for review.

This script is read-only with respect to source datasets and model artifacts.
It writes two review CSVs under reports/model_comparison/:
- all unique different-intent candidates from lexical and semantic audits
- a compact priority sample covering same- and different-intent candidates
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data" / "processed"
REPORT_DIR = ROOT / "reports" / "model_comparison"
SPLITS = ("train", "validation", "test")
SOURCE_FILES = {
    "lexical": REPORT_DIR / "lexical_near_duplicate_pairs.csv",
    "semantic": REPORT_DIR / "semantic_near_duplicate_pairs.csv",
}
SPLIT_PRIORITY = {
    frozenset(("test", "train")): 0,
    frozenset(("validation", "train")): 1,
    frozenset(("test", "validation")): 2,
}
OUTPUT_FIELDS = [
    "candidate_method", "split_pair", "split_pair_priority", "similarity",
    "same_intent", "left_split", "left_row_number", "left_intent",
    "left_instruction", "right_split", "right_row_number", "right_intent",
    "right_instruction", "manual_decision", "review_notes",
]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def load_splits() -> dict[str, list[dict[str, str]]]:
    splits: dict[str, list[dict[str, str]]] = {}
    for name in SPLITS:
        path = DATA_DIR / f"{name}.csv"
        if not path.is_file():
            raise FileNotFoundError(f"Missing processed split: {path}")
        rows = read_csv(path)
        if not rows or "instruction" not in rows[0] or "intent" not in rows[0]:
            raise ValueError(f"Split {name} must contain instruction and intent columns")
        splits[name] = rows
    return splits


def build_review_row(
    candidate: dict[str, str], method: str,
    splits: dict[str, list[dict[str, str]]],
) -> dict[str, Any]:
    left_split = candidate["left_split"]
    right_split = candidate["right_split"]
    if left_split not in splits or right_split not in splits:
        raise ValueError(f"Unknown split pair: {left_split}, {right_split}")

    left_number = int(candidate["left_row_number"])
    right_number = int(candidate["right_row_number"])
    left_rows = splits[left_split]
    right_rows = splits[right_split]
    if not (1 <= left_number <= len(left_rows)):
        raise ValueError(f"Invalid {left_split} row number: {left_number}")
    if not (1 <= right_number <= len(right_rows)):
        raise ValueError(f"Invalid {right_split} row number: {right_number}")

    left = left_rows[left_number - 1]
    right = right_rows[right_number - 1]
    # Cross-check audit labels against the actual prepared split rows.
    if left["intent"] != candidate["left_intent"]:
        raise ValueError(f"Left label mismatch at {left_split} row {left_number}")
    if right["intent"] != candidate["right_intent"]:
        raise ValueError(f"Right label mismatch at {right_split} row {right_number}")

    same_intent = left["intent"] == right["intent"]
    if str(candidate["same_intent"]).strip().lower() not in {"true", "false"}:
        raise ValueError("Invalid same_intent value in candidate report")
    reported_same = candidate["same_intent"].strip().lower() == "true"
    if same_intent != reported_same:
        raise ValueError("same_intent flag differs from source split labels")

    split_priority = SPLIT_PRIORITY.get(frozenset((left_split, right_split)), 9)
    return {
        "candidate_method": method,
        "split_pair": f"{left_split}_vs_{right_split}",
        "split_pair_priority": split_priority,
        "similarity": float(candidate["similarity"]),
        "same_intent": same_intent,
        "left_split": left_split,
        "left_row_number": left_number,
        "left_intent": left["intent"],
        "left_instruction": left["instruction"],
        "right_split": right_split,
        "right_row_number": right_number,
        "right_intent": right["intent"],
        "right_instruction": right["instruction"],
        "manual_decision": "",
        "review_notes": "",
    }


def deduplicate(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    best: dict[tuple[Any, ...], dict[str, Any]] = {}
    for row in rows:
        left_key = (row["left_split"], row["left_row_number"])
        right_key = (row["right_split"], row["right_row_number"])
        endpoints = tuple(sorted((left_key, right_key)))
        key = (row["candidate_method"], endpoints)
        previous = best.get(key)
        if previous is None or row["similarity"] > previous["similarity"]:
            best[key] = row
    return list(best.values())


def run() -> dict[str, Any]:
    splits = load_splits()
    all_rows: list[dict[str, Any]] = []
    method_counts: dict[str, int] = {}

    for method, path in SOURCE_FILES.items():
        if not path.is_file():
            raise FileNotFoundError(f"Missing {method} candidate file: {path}")
        candidates = read_csv(path)
        method_counts[method] = len(candidates)
        converted = [build_review_row(row, method, splits) for row in candidates]
        all_rows.extend(deduplicate(converted))

    different_intent = [row for row in all_rows if not row["same_intent"]]
    different_intent.sort(
        key=lambda row: (row["split_pair_priority"], -row["similarity"])
    )
    all_cross_path = REPORT_DIR / "manual_review_all_cross_intent.csv"
    write_csv(all_cross_path, different_intent)

    # Keep the human-review starter set manageable, with each method kept in
    # its own similarity scale. Scores from lexical and semantic methods must
    # not be compared as though they shared a common calibration.
    priority_sample: list[dict[str, Any]] = []
    group_counts: dict[str, int] = {}
    for method in ("lexical", "semantic"):
        method_rows = [row for row in all_rows if row["candidate_method"] == method]
        for same in (False, True):
            group = [row for row in method_rows if row["same_intent"] is same]
            group.sort(
                key=lambda row: (row["split_pair_priority"], -row["similarity"])
            )
            limit = 100 if not same else 50
            priority_sample.extend(group[:limit])
            group_counts[f"{method}_{'same' if same else 'different'}_intent"] = len(group)

    priority_path = REPORT_DIR / "manual_review_priority_sample.csv"
    write_csv(priority_path, priority_sample)

    summary = {
        "status": "exported_for_manual_review",
        "source_candidate_rows": method_counts,
        "unique_candidate_pairs_by_method": {
            method: sum(1 for row in all_rows if row["candidate_method"] == method)
            for method in SOURCE_FILES
        },
        "unique_different_intent_candidate_rows": len(different_intent),
        "priority_sample_rows": len(priority_sample),
        "priority_sample_group_counts": group_counts,
        "manual_review_completed": False,
        "source_datasets_modified": False,
        "model_artifacts_modified": False,
        "files": {
            "all_cross_intent": str(all_cross_path.relative_to(ROOT)),
            "priority_sample": str(priority_path.relative_to(ROOT)),
        },
        "note": "Similarity candidates are not proof of leakage. Review actual instruction pairs and labels manually. Lexical and semantic scores are separate, uncalibrated scales.",
    }
    (REPORT_DIR / "manual_review_export_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    run()
