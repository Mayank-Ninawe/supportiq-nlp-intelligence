#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
export HF_HOME="${HF_HOME:-/var/data/huggingface}"
export HF_HUB_DISABLE_TELEMETRY="1"
export TOKENIZERS_PARALLELISM="false"
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}"
export MKL_NUM_THREADS="${MKL_NUM_THREADS:-1}"
export SUPPORTIQ_DISTILBERT_DEVICE="${SUPPORTIQ_DISTILBERT_DEVICE:-cpu}"

# Models are downloaded at runtime into the attached persistent disk. Never download
# private weights during the build or copy them into the Git checkout.
MODEL_OUTPUT="$(python "$REPO_ROOT/deployment/scripts/fetch_model_artifacts.py")"
printf '%s\n' "$MODEL_OUTPUT"

export SUPPORTIQ_TFIDF_MODEL_PATH="$(printf '%s\n' "$MODEL_OUTPUT" | sed -n 's/^SUPPORTIQ_TFIDF_MODEL_PATH=//p' | tail -n 1)"
export SUPPORTIQ_DISTILBERT_MODEL_DIR="$(printf '%s\n' "$MODEL_OUTPUT" | sed -n 's/^SUPPORTIQ_DISTILBERT_MODEL_DIR=//p' | tail -n 1)"

if [[ ! -f "$SUPPORTIQ_TFIDF_MODEL_PATH" || ! -f "$SUPPORTIQ_DISTILBERT_MODEL_DIR/config.json" ]]; then
  echo "STARTUP_BLOCKED: model artifact paths are invalid." >&2
  exit 1
fi

export PYTHONPATH="$REPO_ROOT/backend${PYTHONPATH:+:$PYTHONPATH}"
cd "$REPO_ROOT/backend"
exec python -m uvicorn app.main:app \
  --host 0.0.0.0 \
  --port "${PORT:-10000}" \
  --workers 1 \
  --proxy-headers
