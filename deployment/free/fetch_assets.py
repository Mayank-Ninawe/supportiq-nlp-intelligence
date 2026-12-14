import hashlib
import json
import os
import shutil
import urllib.request
from pathlib import Path

REPO_ID = "Mayank2219/supportiq-browser-models"
REVISION = "1f905a5b644e9890058bb48c5471f21c3ab8562d"

ROOT = Path(__file__).resolve().parents[2]
TARGET = ROOT / "backend" / "runtime_assets"
STAGING = ROOT / "backend" / "runtime_assets.staging"

def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()

def download(remote_path, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)

    url = (
        f"https://huggingface.co/{REPO_ID}/resolve/"
        f"{REVISION}/{remote_path}"
    )

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "SupportIQ-Free-Backend/1.0"},
    )

    print("Downloading:", remote_path, flush=True)

    with urllib.request.urlopen(request, timeout=240) as response:
        with destination.open("wb") as output:
            while True:
                block = response.read(1024 * 1024)
                if not block:
                    break
                output.write(block)

    if not destination.is_file() or destination.stat().st_size == 0:
        raise RuntimeError(f"Empty download: {remote_path}")

def main():
    if STAGING.exists():
        shutil.rmtree(STAGING)

    STAGING.mkdir(parents=True)

    try:
        manifest_path = STAGING / "manifest.json"
        download("backend-runtime/manifest.json", manifest_path)

        manifest = json.loads(
            manifest_path.read_text(encoding="utf-8")
        )

        files = {
            "backend-runtime/distilbert_int8_dynamic.onnx":
                STAGING / "distilbert_int8_dynamic.onnx",
            "distilbert/tokenizer.json":
                STAGING / "distilbert" / "tokenizer.json",
            "distilbert/config.json":
                STAGING / "distilbert" / "config.json",
            "distilbert/labels.json":
                STAGING / "distilbert" / "labels.json",
            "tfidf/model.json":
                STAGING / "tfidf" / "model.json",
        }

        for remote_path, local_path in files.items():
            download(remote_path, local_path)

        expected_hashes = {
            "distilbert_int8_dynamic.onnx": manifest["model_sha256"],
            "distilbert/tokenizer.json": manifest["tokenizer_sha256"],
            "tfidf/model.json": manifest["tfidf_sha256"],
        }

        for relative_path, expected in expected_hashes.items():
            local_path = STAGING / relative_path
            actual = sha256(local_path)

            if actual != expected:
                raise RuntimeError(
                    f"SHA-256 mismatch for {relative_path}: {actual}"
                )

        labels = json.loads(
            (STAGING / "distilbert" / "labels.json").read_text(
                encoding="utf-8"
            )
        )["labels"]

        tfidf = json.loads(
            (STAGING / "tfidf" / "model.json").read_text(
                encoding="utf-8"
            )
        )

        config = json.loads(
            (STAGING / "distilbert" / "config.json").read_text(
                encoding="utf-8"
            )
        )

        if labels != manifest["labels"] or tfidf["classes"] != labels:
            raise RuntimeError("Model label ordering mismatch.")

        if config.get("model_type") != "distilbert":
            raise RuntimeError("Unexpected model configuration.")

        if int(config["pad_token_id"]) != int(manifest["pad_token_id"]):
            raise RuntimeError("Model padding configuration mismatch.")

        if len(labels) != 27:
            raise RuntimeError("Expected 27 intent labels.")

        (STAGING / "manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n",
            encoding="utf-8",
        )

        if TARGET.exists():
            shutil.rmtree(TARGET)

        STAGING.replace(TARGET)

        print("\nASSET_REVISION:", REVISION)
        print("ASSET_MODEL_BYTES:", (TARGET / "distilbert_int8_dynamic.onnx").stat().st_size)
        print("ASSET_TFIDF_BYTES:", (TARGET / "tfidf/model.json").stat().st_size)
        print("ASSET_SHA256_VALIDATION=PASS")
        print("ASSET_LABEL_VALIDATION=PASS")
        print("MODEL_ASSET_FETCH=PASS")

    except Exception:
        if STAGING.exists():
            shutil.rmtree(STAGING)
        raise

if __name__ == "__main__":
    main()