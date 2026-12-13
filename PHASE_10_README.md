# SupportIQ — Phase 10 Implementation Package

## Scope

This package compares the existing TF-IDF + Logistic Regression and fine-tuned DistilBERT artifacts. It does not retrain, overwrite, or register either model with FastAPI.

Implemented components:

1. `ml/scripts/compare_models.py` — verifies the recorded dataset/model checksums, aligns saved predictions to the exact processed test rows, calculates common metrics, per-intent metrics, confusion matrices, paired error analysis, exact McNemar test, and paired bootstrap confidence intervals.
2. `ml/scripts/audit_near_duplicates.py` — checks exact normalized cross-split overlaps and generates lexical character-ngram and pinned base-DistilBERT semantic nearest-neighbor candidates. Candidate pairs are not proof of leakage and require manual review.
3. `ml/scripts/benchmark_inference.py` — benchmarks TF-IDF CPU, DistilBERT CPU, and DistilBERT CUDA when available. Timing includes tokenization and model inference, and GPU timings synchronize CUDA.
4. `ml/scripts/generate_model_selection_report.py` — assembles the evidence into a human-review model-selection report. It intentionally does not automatically pick a production winner.
5. `ml/tests/test_phase10.py` — isolated unit tests for comparison, audit and benchmark utilities.

## Environment

The existing project virtual environment already contains the required core packages based on the Phase 10 preflight:

- NumPy 2.5.5
- SciPy 1.18.1
- scikit-learn 1.9.1
- joblib 1.6.0
- PyTorch 2.14.1+cu130
- Transformers 5.27.1

Pandas and psutil are not required. The benchmark uses the Windows process-memory API through `ctypes` and PyTorch CUDA memory counters.

## Install package files

Extract this archive into the repository root, preserving paths. It adds files under `ml/scripts`, `ml/tests`, `docs/ml`, and `PHASE_10_README.md` only.

## Recommended one-command runner (PowerShell)

The archive includes `run_phase10.ps1`, which performs the full sequence in order and stops immediately if a stage fails. After extracting the archive into the repository root, run:

```powershell
cd D:\supportiq-nlp-intelligence
.\run_phase10.ps1
```

If the pinned base checkpoint is not in the Hugging Face cache and network access is available:

```powershell
.\run_phase10.ps1 -AllowModelDownload
```

If semantic embedding generation runs out of GPU memory, use a smaller batch or CPU:

```powershell
.\run_phase10.ps1 -EmbeddingBatchSize 8 -MatrixBatchSize 64
# Or run the semantic embedding step on CPU:
.\run_phase10.ps1 -CpuSemanticAudit -EmbeddingBatchSize 8 -MatrixBatchSize 64
```

If CUDA benchmarking with batch size 32 runs out of memory:

```powershell
.\run_phase10.ps1 -BenchmarkBatchSizes 1,8
```

## Full Phase 10 execution order (PowerShell)

Run from `D:\supportiq-nlp-intelligence` using the project `.venv` Python:

```powershell
$ErrorActionPreference = "Stop"
cd D:\supportiq-nlp-intelligence
$root = "D:\supportiq-nlp-intelligence"
$python = "$root\.venv\Scripts\python.exe"

# 1. Syntax compilation
& $python -m py_compile `
    .\ml\scripts\compare_models.py `
    .\ml\scripts\audit_near_duplicates.py `
    .\ml\scripts\benchmark_inference.py `
    .\ml\scripts\generate_model_selection_report.py `
    .\ml\tests\test_phase10.py
if ($LASTEXITCODE -ne 0) { throw "Phase 10 Python compilation failed." }

# 2. Unit tests
& $python -m unittest discover -s .\ml\tests -p "test_phase10.py" -v
if ($LASTEXITCODE -ne 0) { throw "Phase 10 unit tests failed." }

# 3. Unified integrity + comparative evaluation + paired statistics
& $python .\ml\scripts\compare_models.py --bootstrap-iterations 2000
if ($LASTEXITCODE -ne 0) { throw "Model comparison failed." }

# 4. Full lexical + semantic cross-split near-duplicate audit.
# The base DistilBERT checkpoint is loaded from the local Hugging Face cache.
& $python .\ml\scripts\audit_near_duplicates.py `
    --device auto `
    --embedding-batch-size 16 `
    --matrix-batch-size 128 `
    --max-length 128 `
    --top-k 3 `
    --lexical-threshold 0.82 `
    --semantic-threshold 0.90
if ($LASTEXITCODE -ne 0) { throw "Near-duplicate audit failed." }

# 5. Fair local inference benchmark: CPU for both, CUDA for DistilBERT if available.
& $python .\ml\scripts\benchmark_inference.py `
    --samples 512 `
    --single-repeats 100 `
    --warmup 10 `
    --batch-repeats 2 `
    --batch-sizes 1 8 32 `
    --torch-threads 4 `
    --max-length 128 `
    --seed 42
if ($LASTEXITCODE -ne 0) { throw "Inference benchmark failed." }

# 6. Generate the evidence-based human-review report
& $python .\ml\scripts\generate_model_selection_report.py
if ($LASTEXITCODE -ne 0) { throw "Model-selection report generation failed." }

# 7. Re-run tests and inspect generated outputs
& $python -m unittest discover -s .\ml\tests -p "test_phase10.py" -v
if ($LASTEXITCODE -ne 0) { throw "Final Phase 10 tests failed." }

Write-Host "`n=== PHASE 10 REPORT FILES ===" -ForegroundColor Cyan
Get-ChildItem .\reports\model_comparison -File | Select-Object Name, Length

Write-Host "`n=== MODEL SELECTION REPORT ===" -ForegroundColor Cyan
Get-Content .\docs\ml\MODEL_SELECTION_REPORT.md -Encoding UTF8

Write-Host "`n=== GIT STATUS ===" -ForegroundColor Cyan
git status --short
```

## Recovery options

- If the base checkpoint is not in the local Hugging Face cache and network access is available, rerun the near-duplicate audit with `--allow-download`.
- If CUDA runs out of memory during semantic embedding generation, rerun with `--embedding-batch-size 8 --matrix-batch-size 64`. If necessary, use `--device cpu`.
- If GPU benchmarking with batch size 32 runs out of memory, rerun the benchmark with `--batch-sizes 1 8`.
- A failed stage must be diagnosed before continuing. Do not skip it and do not run later stages against partial or missing reports.
- The scripts do not delete previous reports automatically. Review existing generated files before a deliberate rerun.

## Output files

The scripts write generated evaluation evidence to `reports/model_comparison/`:

- `integrity_check.json`
- `comparative_metrics.json` and `.csv`
- `per_class_comparison.csv`
- `tfidf_confusion_matrix.csv`
- `distilbert_confusion_matrix.csv`
- `paired_error_analysis.csv`
- `statistical_comparison.json`
- `exact_normalized_cross_split_overlaps.csv`
- `lexical_near_duplicate_pairs.csv`
- `semantic_near_duplicate_pairs.csv`
- `near_duplicate_pairs.csv`
- `near_duplicate_summary.json`
- `benchmark_results.csv`
- `benchmark_metadata.json`
- `model_selection_summary.json`

The model-selection document is generated at `docs/ml/MODEL_SELECTION_REPORT.md`.

## Important methodological limits

- Test set is evaluation-only. No tuning or retraining is performed here.
- Lexical/semantic similarity thresholds generate review candidates; they do not determine leakage automatically.
- Near-duplicate candidate reports use split names and 1-based row numbers, not raw instruction text. Use the row numbers to inspect local processed CSVs.
- Statistical tests apply to the existing test set and do not establish production generalization.
- Local benchmark results are not production API load tests. They exclude networking, server queueing, serialization and concurrent load.
- Dataset is synthetic/hybrid and is not verified historical production support-ticket data.
- The report generator deliberately leaves final model selection as a human decision until candidate review and deployment constraints are considered.

## Git policy

Stage only the intended Phase 10 scripts, tests, README, model-selection report and `reports/model_comparison/` evidence after review. Never stage `/data/raw/`, `/data/processed/*.csv`, or `/ml/artifacts/`. Do not begin FastAPI integration as part of Phase 10.

## Accepted manual-review status

- Reviewed candidate pairs: 40.
- Possible intent-boundary overlaps: 23.
- Related but distinct requests: 12.
- Uncertain requests: 5.
- Unreviewed priority-sample records: 260.
- Independent domain-expert validation: not performed.
- The classifications do not establish confirmed data leakage.

Instruction-bearing review working files remain local-only. The committed evidence contains row references, labels and accepted classifications, without source instruction text.
