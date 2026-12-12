
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import re
import shutil
import statistics
import sys
import unicodedata

from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen


# ---------------------------------------------------------
# Project configuration
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_REPOSITORY = (
    "bitext/Bitext-customer-support-llm-chatbot-training-dataset"
)

DATASET_FILENAME = (
    "Bitext_Sample_Customer_Support_Training_Dataset_27K_responses-v11.csv"
)

DATASET_URL = (
    "https://huggingface.co/datasets/"
    f"{DATASET_REPOSITORY}/resolve/main/{DATASET_FILENAME}"
)

DATASET_LICENSE = "CDLA-Sharing-1.0"

RAW_DIRECTORY = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIRECTORY = PROJECT_ROOT / "data" / "processed"
AUDIT_DIRECTORY = PROJECT_ROOT / "reports" / "data_audit"

RAW_DATASET_PATH = RAW_DIRECTORY / DATASET_FILENAME

REQUIRED_COLUMNS = ("instruction", "intent")

EXPECTED_SOURCE_METADATA = {
    "rows": 26872,
    "intents": 27,
    "categories_in_dataset_card": 10,
    "categories_in_current_hf_viewer": 11,
}

PLACEHOLDER_PATTERN = re.compile(r"\{\{([^{}]+)\}\}")


# ---------------------------------------------------------
# General utilities
# ---------------------------------------------------------

def utc_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def write_json(path: Path, payload: dict) -> None:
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


def normalize_instruction(text: str) -> str:
    """
    Normalize text only for duplicate detection.

    The original instruction is preserved in prepared data.
    Punctuation is intentionally preserved to avoid overly
    aggressive duplicate matching.
    """

    normalized = unicodedata.normalize("NFKC", text)
    normalized = normalized.casefold()

    return " ".join(normalized.split())


def ensure_directories() -> None:
    RAW_DIRECTORY.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIRECTORY.mkdir(parents=True, exist_ok=True)
    AUDIT_DIRECTORY.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------
# Dataset acquisition
# ---------------------------------------------------------

def validate_csv_header(path: Path) -> list[str]:
    with path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError("The downloaded CSV has no header.")

        headers = [name.strip() for name in reader.fieldnames]

    if len(headers) != len(set(headers)):
        raise ValueError("Duplicate CSV column names detected.")

    missing = [
        column
        for column in REQUIRED_COLUMNS
        if column not in headers
    ]

    if missing:
        raise ValueError(
            f"Downloaded file is missing required columns: {missing}"
        )

    return headers


def download_dataset(force: bool = False) -> None:
    ensure_directories()

    if RAW_DATASET_PATH.exists() and not force:
        print("Raw dataset already exists.")
        print(f"Location: {RAW_DATASET_PATH}")
        print("Use --force to download it again.")
        return

    temporary_path = RAW_DATASET_PATH.with_suffix(".csv.part")

    request = Request(
        DATASET_URL,
        headers={
            "User-Agent": "SupportIQ-Dataset-Acquisition/1.0",
        },
    )

    try:
        print("Downloading the official Bitext CSV...")
        print(f"Source: {DATASET_URL}")

        with urlopen(request, timeout=120) as response:
            if response.status != 200:
                raise RuntimeError(
                    f"Download failed with HTTP {response.status}."
                )

            with temporary_path.open("wb") as output:
                shutil.copyfileobj(response, output)

        if temporary_path.stat().st_size < 10_000:
            raise ValueError(
                "Downloaded file is unexpectedly small. "
                "It may be an HTML error page."
            )

        validate_csv_header(temporary_path)

        temporary_path.replace(RAW_DATASET_PATH)

    except (URLError, OSError, ValueError, RuntimeError) as error:
        if temporary_path.exists():
            temporary_path.unlink()

        raise RuntimeError(
            f"Dataset download failed: {error}"
        ) from error

    print("\nDataset downloaded and header validated.")
    print(f"File: {RAW_DATASET_PATH}")
    print(f"Size: {RAW_DATASET_PATH.stat().st_size:,} bytes")
    print(f"SHA256: {sha256_file(RAW_DATASET_PATH)}")


# ---------------------------------------------------------
# Dataset reading
# ---------------------------------------------------------

def read_dataset() -> tuple[list[str], list[dict[str, str]]]:
    if not RAW_DATASET_PATH.exists():
        raise FileNotFoundError(
            "Raw CSV not found. Run the download command first."
        )

    with RAW_DATASET_PATH.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError("CSV header is missing.")

        fieldnames = [name.strip() for name in reader.fieldnames]

        if len(fieldnames) != len(set(fieldnames)):
            raise ValueError("Duplicate CSV column names detected.")

        reader.fieldnames = fieldnames

        missing = [
            column
            for column in REQUIRED_COLUMNS
            if column not in fieldnames
        ]

        if missing:
            raise ValueError(
                f"Required columns are missing: {missing}"
            )

        rows: list[dict[str, str]] = []

        for raw_row in reader:
            if raw_row is None:
                continue

            row = {
                field: (raw_row.get(field) or "")
                for field in fieldnames
            }

            row["instruction"] = row["instruction"].strip()
            row["intent"] = row["intent"].strip()

            if "category" in row:
                row["category"] = row["category"].strip()

            rows.append(row)

    if not rows:
        raise ValueError("CSV contains no data rows.")

    return fieldnames, rows


# ---------------------------------------------------------
# CSV report utilities
# ---------------------------------------------------------

def write_csv(
    path: Path,
    fieldnames: list[str],
    rows: list[dict[str, str]],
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


def write_distribution(
    path: Path,
    label_name: str,
    counts: Counter,
) -> None:

    output_rows = [
        {
            label_name: label,
            "count": count,
        }
        for label, count in sorted(counts.items())
    ]

    write_csv(
        path,
        [label_name, "count"],
        output_rows,
    )


# ---------------------------------------------------------
# Dataset audit
# ---------------------------------------------------------

def audit_dataset() -> dict:
    ensure_directories()

    fieldnames, rows = read_dataset()

    row_count = len(rows)

    missing_counts = {
        column: sum(
            not row.get(column, "").strip()
            for row in rows
        )
        for column in fieldnames
    }

    intent_counts = Counter(
        row["intent"]
        for row in rows
        if row["intent"]
    )

    category_counts = Counter(
        row.get("category", "").strip()
        for row in rows
        if row.get("category", "").strip()
    )

    flag_counts = Counter(
        row.get("flags", "").strip()
        for row in rows
        if row.get("flags", "").strip()
    )

    intent_category_map: dict[str, set[str]] = defaultdict(set)

    for row in rows:
        intent = row["intent"]
        category = row.get("category", "").strip()

        if intent and category:
            intent_category_map[intent].add(category)

    inconsistent_intent_categories = {
        intent: sorted(categories)
        for intent, categories in intent_category_map.items()
        if len(categories) > 1
    }

    # Exact normalized instruction groups.
    duplicate_groups: dict[str, list[dict[str, str]]] = defaultdict(list)

    for row in rows:
        normalized = normalize_instruction(row["instruction"])

        if normalized:
            duplicate_groups[normalized].append(row)

    repeated_groups = [
        group
        for group in duplicate_groups.values()
        if len(group) > 1
    ]

    conflicting_groups = [
        group
        for group in repeated_groups
        if len({row["intent"] for row in group}) > 1
    ]

    same_intent_duplicate_groups = [
        group
        for group in repeated_groups
        if len({row["intent"] for row in group}) == 1
    ]

    instruction_lengths = [
        len(row["instruction"])
        for row in rows
        if row["instruction"]
    ]

    placeholder_counts = Counter()

    for row in rows:
        for match in PLACEHOLDER_PATTERN.findall(row["instruction"]):
            placeholder_counts[match.strip()] += 1

    invalid_required_rows = sum(
        not row["instruction"] or not row["intent"]
        for row in rows
    )

    report = {
        "created_at_utc": utc_timestamp(),
        "dataset": {
            "name": DATASET_REPOSITORY,
            "source_url": DATASET_URL,
            "license": DATASET_LICENSE,
            "raw_filename": RAW_DATASET_PATH.name,
            "raw_size_bytes": RAW_DATASET_PATH.stat().st_size,
            "raw_sha256": sha256_file(RAW_DATASET_PATH),
        },
        "source_metadata_reference": EXPECTED_SOURCE_METADATA,
        "observed": {
            "rows": row_count,
            "columns": fieldnames,
            "unique_intents": len(intent_counts),
            "unique_categories": len(category_counts),
            "unique_flag_values": len(flag_counts),
            "intent_distribution": dict(sorted(intent_counts.items())),
            "category_distribution": dict(sorted(category_counts.items())),
            "flag_distribution": dict(
                sorted(flag_counts.most_common(30))
            ),
        },
        "quality": {
            "missing_values_by_column": missing_counts,
            "rows_missing_instruction_or_intent": invalid_required_rows,
            "category_mapping_conflicts": (
                inconsistent_intent_categories
            ),
            "duplicate_normalized_instruction_groups": len(
                repeated_groups
            ),
            "duplicate_rows_beyond_first": sum(
                len(group) - 1
                for group in repeated_groups
            ),
            "same_intent_duplicate_groups": len(
                same_intent_duplicate_groups
            ),
            "conflicting_intent_duplicate_groups": len(
                conflicting_groups
            ),
            "rows_in_conflicting_duplicate_groups": sum(
                len(group)
                for group in conflicting_groups
            ),
            "instruction_length": {
                "minimum": min(instruction_lengths, default=0),
                "maximum": max(instruction_lengths, default=0),
                "mean": (
                    round(statistics.mean(instruction_lengths), 2)
                    if instruction_lengths else 0
                ),
                "median": (
                    statistics.median(instruction_lengths)
                    if instruction_lengths else 0
                ),
            },
            "entity_placeholders_in_instruction": {
                "unique_types": len(placeholder_counts),
                "occurrences": sum(placeholder_counts.values()),
                "types": dict(sorted(placeholder_counts.items())),
            },
        },
        "methodology": {
            "duplicate_normalization": (
                "Unicode NFKC, casefold and whitespace collapse. "
                "Punctuation is preserved."
            ),
            "near_duplicate_detection": "Not performed in this phase.",
            "raw_text_included_in_report": False,
        },
        "notes": [
            (
                "The dataset is described by its publisher as a "
                "hybrid synthetic dataset."
            ),
            (
                "The dataset card and viewer differ on category count. "
                "Use the observed CSV distribution as the project source "
                "of truth."
            ),
            (
                "Entity placeholders do not constitute token-level "
                "BIO/NER annotations."
            ),
        ],
    }

    write_json(
        AUDIT_DIRECTORY / "dataset_audit.json",
        report,
    )

    write_distribution(
        AUDIT_DIRECTORY / "intent_distribution.csv",
        "intent",
        intent_counts,
    )

    write_distribution(
        AUDIT_DIRECTORY / "category_distribution.csv",
        "category",
        category_counts,
    )

    write_distribution(
        AUDIT_DIRECTORY / "flags_distribution.csv",
        "flags",
        flag_counts,
    )

    print("\nDATASET AUDIT COMPLETE")
    print("----------------------")
    print(f"Rows: {row_count:,}")
    print(f"Columns: {', '.join(fieldnames)}")
    print(f"Unique intents: {len(intent_counts)}")
    print(f"Unique categories: {len(category_counts)}")
    print(f"Rows missing instruction/intent: {invalid_required_rows}")
    print(f"Duplicate groups: {len(repeated_groups)}")
    print(f"Conflicting duplicate groups: {len(conflicting_groups)}")
    print(f"Entity placeholder types: {len(placeholder_counts)}")

    print("\nIntent distribution:")
    for label, count in sorted(intent_counts.items()):
        print(f"  {label}: {count}")

    print("\nCategory distribution:")
    for label, count in sorted(category_counts.items()):
        print(f"  {label}: {count}")

    print("\nAudit reports:")
    print(AUDIT_DIRECTORY)

    return report


# ---------------------------------------------------------
# Dataset preparation and leakage-safe split
# ---------------------------------------------------------

def prepare_dataset(seed: int = 42) -> None:
    ensure_directories()

    fieldnames, rows = read_dataset()

    # Stage 1: quarantine rows without usable classification input/target.
    candidates: list[dict[str, str]] = []
    quarantine: list[dict[str, str]] = []

    for row in rows:
        reason = None

        if not row["instruction"]:
            reason = "missing_instruction"
        elif not row["intent"]:
            reason = "missing_intent"

        if reason:
            quarantined_row = dict(row)
            quarantined_row["quarantine_reason"] = reason
            quarantine.append(quarantined_row)
        else:
            candidates.append(row)

    # Stage 2: group normalized exact duplicates before splitting.
    duplicate_groups: dict[str, list[dict[str, str]]] = defaultdict(list)

    for row in candidates:
        normalized = normalize_instruction(row["instruction"])
        duplicate_groups[normalized].append(row)

    cleaned_rows: list[dict[str, str]] = []

    removed_same_label_duplicates = 0
    removed_conflicting_duplicate_rows = 0

    for normalized, group in duplicate_groups.items():
        label_set = {row["intent"] for row in group}

        if len(label_set) > 1:
            removed_conflicting_duplicate_rows += len(group)

            for row in group:
                quarantined_row = dict(row)
                quarantined_row["quarantine_reason"] = (
                    "same_normalized_instruction_has_conflicting_intents"
                )
                quarantine.append(quarantined_row)

            continue

        # Keep first source occurrence; quarantine the later exact duplicates.
        cleaned_rows.append(group[0])

        for duplicate in group[1:]:
            removed_same_label_duplicates += 1

            quarantined_row = dict(duplicate)
            quarantined_row["quarantine_reason"] = (
                "exact_normalized_duplicate_same_intent"
            )
            quarantine.append(quarantined_row)

    if not cleaned_rows:
        raise ValueError(
            "No usable records remain after validation and deduplication."
        )

    # Stage 3: ensure every intent can be represented in all three splits.
    rows_by_intent: dict[str, list[dict[str, str]]] = defaultdict(list)

    for row in cleaned_rows:
        rows_by_intent[row["intent"]].append(row)

    too_small_classes = {
        intent: len(group)
        for intent, group in rows_by_intent.items()
        if len(group) < 10
    }

    if too_small_classes:
        raise ValueError(
            "Some classes have fewer than 10 usable rows. "
            "Review the audit before splitting: "
            f"{too_small_classes}"
        )

    # Stage 4: deterministic stratified 80/10/10 split.
    rng = random.Random(seed)

    splits: dict[str, list[dict[str, str]]] = {
        "train": [],
        "validation": [],
        "test": [],
    }

    for intent in sorted(rows_by_intent):
        group = list(rows_by_intent[intent])
        rng.shuffle(group)

        total = len(group)

        validation_count = max(1, round(total * 0.10))
        test_count = max(1, round(total * 0.10))
        train_count = total - validation_count - test_count

        if train_count < 1:
            raise ValueError(
                f"Not enough records for intent '{intent}'."
            )

        train_end = train_count
        validation_end = train_end + validation_count

        splits["train"].extend(group[:train_end])
        splits["validation"].extend(group[train_end:validation_end])
        splits["test"].extend(group[validation_end:])

    for split_rows in splits.values():
        rng.shuffle(split_rows)

    # Stage 5: verify that normalized exact text cannot cross split boundaries.
    normalized_sets = {
        split_name: {
            normalize_instruction(row["instruction"])
            for row in split_rows
        }
        for split_name, split_rows in splits.items()
    }

    if normalized_sets["train"] & normalized_sets["validation"]:
        raise AssertionError("Train/validation duplicate leakage detected.")

    if normalized_sets["train"] & normalized_sets["test"]:
        raise AssertionError("Train/test duplicate leakage detected.")

    if normalized_sets["validation"] & normalized_sets["test"]:
        raise AssertionError("Validation/test duplicate leakage detected.")

    # Stage 6: write local CSV files.
    for split_name, split_rows in splits.items():
        write_csv(
            PROCESSED_DIRECTORY / f"{split_name}.csv",
            fieldnames,
            split_rows,
        )

    quarantine_fields = fieldnames + ["quarantine_reason"]

    write_csv(
        PROCESSED_DIRECTORY / "quarantine.csv",
        quarantine_fields,
        quarantine,
    )

    # Stage 7: write reproducibility manifest.
    split_distributions = {}

    for split_name, split_rows in splits.items():
        split_distributions[split_name] = dict(
            sorted(
                Counter(
                    row["intent"]
                    for row in split_rows
                ).items()
            )
        )

    manifest = {
        "created_at_utc": utc_timestamp(),
        "dataset": DATASET_REPOSITORY,
        "source_url": DATASET_URL,
        "license": DATASET_LICENSE,
        "raw_filename": RAW_DATASET_PATH.name,
        "raw_sha256": sha256_file(RAW_DATASET_PATH),
        "random_seed": seed,
        "split_strategy": "stratified_by_intent",
        "requested_split_ratio": {
            "train": 0.80,
            "validation": 0.10,
            "test": 0.10,
        },
        "raw_rows": len(rows),
        "usable_rows_after_cleaning": len(cleaned_rows),
        "quarantined_rows": len(quarantine),
        "quarantine_reason_counts": dict(
            sorted(
                Counter(
                    row["quarantine_reason"]
                    for row in quarantine
                ).items()
            )
        ),
        "short_instruction_rows_retained": sum(
            len(row["instruction"]) < 12
            for row in cleaned_rows
        ),
        "short_instruction_policy": (
            "Retained in training data; API minimum-length validation "
            "is a separate inference request rule."
        ),
        "removed_same_label_duplicates": removed_same_label_duplicates,
        "removed_conflicting_duplicate_rows": (
            removed_conflicting_duplicate_rows
        ),
        "unique_intents": len(rows_by_intent),
        "unique_categories": len({
            row.get("category", "")
            for row in cleaned_rows
            if row.get("category", "")
        }),
        "split_row_counts": {
            name: len(split_rows)
            for name, split_rows in splits.items()
        },
        "intent_distribution_by_split": split_distributions,
        "input_column": "instruction",
        "target_column": "intent",
        "unused_columns_for_intent_classifier": [
            column
            for column in ("response", "flags")
            if column in fieldnames
        ],
        "exact_duplicate_leakage_check": "passed",
        "near_duplicate_leakage_check": "not_performed",
        "raw_dataset_modified": False,
    }

    write_json(
        PROCESSED_DIRECTORY / "dataset_manifest.json",
        manifest,
    )

    print("\nDATASET PREPARATION COMPLETE")
    print("----------------------------")
    print(f"Raw rows: {len(rows):,}")
    print(f"Usable rows: {len(cleaned_rows):,}")
    print(f"Quarantined rows: {len(quarantine):,}")
    print(f"Same-label duplicates removed: {removed_same_label_duplicates:,}")
    print(
        "Conflicting duplicate rows quarantined: "
        f"{removed_conflicting_duplicate_rows:,}"
    )

    for split_name, split_rows in splits.items():
        print(f"{split_name.capitalize()}: {len(split_rows):,} rows")

    print(f"\nPrepared files: {PROCESSED_DIRECTORY}")
    print(f"Manifest: {PROCESSED_DIRECTORY / 'dataset_manifest.json'}")


# ---------------------------------------------------------
# Command line interface
# ---------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(
        description="SupportIQ Bitext dataset acquisition and preparation."
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    download_parser = subparsers.add_parser(
        "download",
        help="Download the official raw dataset.",
    )
    download_parser.add_argument(
        "--force",
        action="store_true",
        help="Replace the existing raw dataset.",
    )

    subparsers.add_parser(
        "audit",
        help="Inspect the raw dataset and generate audit reports.",
    )

    prepare_parser = subparsers.add_parser(
        "prepare",
        help="Clean, quarantine and create stratified data splits.",
    )
    prepare_parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed. Default: 42.",
    )

    args = parser.parse_args()

    try:
        if args.command == "download":
            download_dataset(force=args.force)

        elif args.command == "audit":
            audit_dataset()

        elif args.command == "prepare":
            audit_dataset()
            prepare_dataset(seed=args.seed)

        return 0

    except Exception as error:
        print(
            f"\nDATASET PIPELINE FAILED: {error}",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
