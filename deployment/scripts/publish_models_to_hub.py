#!/usr/bin/env python3
"""Publish only the trained SupportIQ inference artifacts to a PRIVATE Hub model repo.

Use a write-scoped Hugging Face token locally. Never put HF_TOKEN in source control.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
TFIDF_PATH = REPO_ROOT / "ml" / "artifacts" / "tfidf_logreg_baseline.joblib"
DISTILBERT_DIR = REPO_ROOT / "ml" / "artifacts" / "distilbert_intent_classifier"
ALLOWED_FILES = {
    "config.json",
    "model.safetensors",
    "pytorch_model.bin",
    "model.safetensors.index.json",
    "pytorch_model.bin.index.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "vocab.txt",
    "added_tokens.json",
}


def validate_local_artifacts() -> list[Path]:
    if not TFIDF_PATH.is_file():
        raise FileNotFoundError(f"Missing trusted local TF-IDF artifact: {TFIDF_PATH}")
    if not DISTILBERT_DIR.is_dir():
        raise FileNotFoundError(f"Missing trusted local DistilBERT directory: {DISTILBERT_DIR}")
    if not (DISTILBERT_DIR / "config.json").is_file():
        raise FileNotFoundError("DistilBERT config.json is missing.")
    weights = [
        p for p in DISTILBERT_DIR.iterdir()
        if p.is_file() and (p.name in {"model.safetensors", "pytorch_model.bin"} or
                            (p.name.startswith("model-") and p.suffix == ".safetensors") or
                            (p.name.startswith("pytorch_model-") and p.suffix == ".bin"))
    ]
    if not weights:
        raise FileNotFoundError("No root-level DistilBERT model weight file was found.")
    tokenizer_files = ["tokenizer.json", "vocab.txt"]
    if not any((DISTILBERT_DIR / name).is_file() for name in tokenizer_files):
        raise FileNotFoundError("No supported tokenizer.json or vocab.txt file was found.")
    selected = [p for p in DISTILBERT_DIR.rglob("*") if p.is_file() and p.name in ALLOWED_FILES]
    selected = [p for p in selected if not any(part.startswith("checkpoint-") for part in p.parts)]
    if not any(p.name in {"model.safetensors", "pytorch_model.bin"} or p.name.startswith(("model-", "pytorch_model-")) for p in selected):
        raise FileNotFoundError("The filtered publish set does not contain model weights.")
    if not any(p.name in tokenizer_files for p in selected):
        raise FileNotFoundError("The filtered publish set does not contain tokenizer files.")
    return sorted(selected)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-id", required=True, help="Hugging Face model repo, e.g. username/supportiq-models")
    args = parser.parse_args()

    try:
        from huggingface_hub import HfApi
    except ImportError as exc:
        raise SystemExit("huggingface_hub is not installed in the selected Python environment.") from exc

    local_files = validate_local_artifacts()
    token = os.getenv("HF_TOKEN")
    api = HfApi(token=token)
    repo_url = api.create_repo(repo_id=args.repo_id, repo_type="model", private=True, exist_ok=True)
    info = api.repo_info(repo_id=args.repo_id, repo_type="model")
    if not getattr(info, "private", False):
        raise SystemExit("The target Hub repository is not private. Use a new private model repository.")

    print(f"PRIVATE_REPOSITORY_VERIFIED: {repo_url}")
    print(f"TFIDF_BYTES: {TFIDF_PATH.stat().st_size}")
    api.upload_file(
        path_or_fileobj=str(TFIDF_PATH),
        path_in_repo="tfidf/tfidf_logreg_baseline.joblib",
        repo_id=args.repo_id,
        repo_type="model",
        commit_message="Upload SupportIQ TF-IDF inference artifact",
    )

    # Upload only inference config, tokenizer and weight files. Trainer checkpoints,
    # optimizer state, datasets and review CSVs are deliberately excluded.
    api.upload_folder(
        folder_path=str(DISTILBERT_DIR),
        path_in_repo="distilbert",
        repo_id=args.repo_id,
        repo_type="model",
        allow_patterns=[p.relative_to(DISTILBERT_DIR).as_posix() for p in local_files],
        commit_message="Upload SupportIQ DistilBERT inference artifact",
    )
    final_info = api.repo_info(repo_id=args.repo_id, repo_type="model")
    revision = getattr(final_info, "sha", None)
    if not revision or len(revision) != 40:
        raise RuntimeError("Hub upload completed but a full immutable commit revision could not be confirmed.")

    print("MODEL_ARTIFACT_UPLOAD_COMPLETE")
    print(f"HF_MODEL_REPO_ID={args.repo_id}")
    print(f"HF_MODEL_REVISION={revision}")
    print("Copy the repository ID and full revision into Render's environment variables.")
    print("HF_TOKEN is never printed; set a separate read-only/fine-grained token in Render.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # avoid dumping credential-bearing request internals
        print(f"MODEL_PUBLISH_FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(1)
