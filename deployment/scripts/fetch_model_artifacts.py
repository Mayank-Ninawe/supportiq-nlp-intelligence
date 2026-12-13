#!/usr/bin/env python3
"""Download a pinned private SupportIQ model snapshot into the persistent cache."""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path


def main() -> int:
    repo_id = os.getenv("HF_MODEL_REPO_ID", "").strip()
    revision = os.getenv("HF_MODEL_REVISION", "").strip()
    token = os.getenv("HF_TOKEN") or None
    hf_home = Path(os.getenv("HF_HOME", "/var/data/huggingface")).expanduser()

    if not repo_id or "/" not in repo_id:
        raise RuntimeError("HF_MODEL_REPO_ID must be set to owner/private-model-repo.")
    if not re.fullmatch(r"[0-9a-fA-F]{40}", revision):
        raise RuntimeError("HF_MODEL_REVISION must be the full 40-character Hub commit SHA from the upload step.")

    from huggingface_hub import HfApi, snapshot_download

    repo_info = HfApi(token=token).repo_info(repo_id=repo_id, repo_type="model", revision=revision)
    if not getattr(repo_info, "private", False):
        raise RuntimeError("Configured Hub model repository is not private.")

    hf_home.mkdir(parents=True, exist_ok=True)
    snapshot = Path(snapshot_download(
        repo_id=repo_id,
        repo_type="model",
        revision=revision,
        cache_dir=str(hf_home),
        token=token,
    )).resolve()
    tfidf = snapshot / "tfidf" / "tfidf_logreg_baseline.joblib"
    distilbert = snapshot / "distilbert"
    if not tfidf.is_file():
        raise FileNotFoundError("Pinned model snapshot is missing tfidf/tfidf_logreg_baseline.joblib.")
    if not (distilbert / "config.json").is_file():
        raise FileNotFoundError("Pinned model snapshot is missing distilbert/config.json.")
    if not any((distilbert / name).is_file() for name in ("model.safetensors", "pytorch_model.bin")) and not any(distilbert.glob("model-*.safetensors")) and not any(distilbert.glob("pytorch_model-*.bin")):
        raise FileNotFoundError("Pinned model snapshot is missing DistilBERT model weights.")
    if not any((distilbert / name).is_file() for name in ("tokenizer.json", "vocab.txt")):
        raise FileNotFoundError("Pinned model snapshot is missing supported tokenizer files.")

    print(f"MODEL_SNAPSHOT_READY={snapshot}")
    print(f"SUPPORTIQ_TFIDF_MODEL_PATH={tfidf}")
    print(f"SUPPORTIQ_DISTILBERT_MODEL_DIR={distilbert}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"MODEL_DOWNLOAD_FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(1)
