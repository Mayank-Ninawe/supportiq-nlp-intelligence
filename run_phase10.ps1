param(
    [switch]$AllowModelDownload,
    [switch]$CpuSemanticAudit,
    [int]$EmbeddingBatchSize = 16,
    [int]$MatrixBatchSize = 128,
    [int]$BenchmarkSamples = 512,
    [int]$SingleRepeats = 100,
    [int[]]$BenchmarkBatchSizes = @(1, 8, 32)
)

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
Set-Location $root
$python = Join-Path $root ".venv\Scripts\python.exe"

if (!(Test-Path $python)) {
    throw "Project virtual-environment Python was not found: $python"
}

$requiredPaths = @(
    ".\data\raw\Bitext_Sample_Customer_Support_Training_Dataset_27K_responses-v11.csv",
    ".\data\processed\dataset_manifest.json",
    ".\data\processed\train.csv",
    ".\data\processed\validation.csv",
    ".\data\processed\test.csv",
    ".\ml\artifacts\tfidf_logreg_baseline.joblib",
    ".\ml\artifacts\distilbert_intent_classifier\config.json",
    ".\ml\artifacts\distilbert_intent_classifier\model.safetensors",
    ".\reports\model_evaluation\test_predictions.csv",
    ".\reports\model_evaluation_distilbert\test_predictions.csv"
)

foreach ($path in $requiredPaths) {
    if (!(Test-Path (Join-Path $root $path))) {
        throw "Required Phase 10 input is missing: $path"
    }
}

function Invoke-PythonStep {
    param(
        [Parameter(Mandatory = $true)][string]$Label,
        [Parameter(Mandatory = $true)][string[]]$Arguments
    )
    Write-Host "`n========================================" -ForegroundColor Cyan
    Write-Host $Label -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan
    & $python @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$Label failed with exit code $LASTEXITCODE. Stopping Phase 10; do not skip this stage."
    }
}

$compileFiles = @(
    ".\ml\scripts\compare_models.py",
    ".\ml\scripts\audit_near_duplicates.py",
    ".\ml\scripts\benchmark_inference.py",
    ".\ml\scripts\generate_model_selection_report.py",
    ".\ml\tests\test_phase10.py"
)

Invoke-PythonStep -Label "Phase 10.0 - Python syntax compilation" -Arguments (@("-m", "py_compile") + $compileFiles)
Invoke-PythonStep -Label "Phase 10.0 - Full ML unit-test suite" -Arguments @("-m", "unittest", "discover", "-s", ".\ml\tests", "-p", "test_*.py", "-v")
Invoke-PythonStep -Label "Phase 10.1 + 10.2 + 10.3 - Integrity, aligned comparison, paired statistics and error analysis" -Arguments @(".\ml\scripts\compare_models.py", "--bootstrap-iterations", "2000")

$auditArgs = @(
    ".\ml\scripts\audit_near_duplicates.py",
    "--device", $(if ($CpuSemanticAudit) { "cpu" } else { "auto" }),
    "--embedding-batch-size", "$EmbeddingBatchSize",
    "--matrix-batch-size", "$MatrixBatchSize",
    "--max-length", "128",
    "--top-k", "3",
    "--lexical-threshold", "0.82",
    "--semantic-threshold", "0.90"
)
if ($AllowModelDownload) {
    $auditArgs += "--allow-download"
}
Invoke-PythonStep -Label "Phase 10.4 - Exact, lexical and semantic cross-split near-duplicate audit" -Arguments $auditArgs

$benchmarkArgs = @(
    ".\ml\scripts\benchmark_inference.py",
    "--samples", "$BenchmarkSamples",
    "--single-repeats", "$SingleRepeats",
    "--warmup", "10",
    "--batch-repeats", "2",
    "--batch-sizes"
) + @($BenchmarkBatchSizes | ForEach-Object { "$_" }) + @(
    "--torch-threads", "4",
    "--max-length", "128",
    "--seed", "42"
)
Invoke-PythonStep -Label "Phase 10.5 - CPU/GPU inference, latency, throughput and memory benchmark" -Arguments $benchmarkArgs
Invoke-PythonStep -Label "Phase 10.6 - Evidence-based human-review model-selection report" -Arguments @(".\ml\scripts\generate_model_selection_report.py")
Invoke-PythonStep -Label "Phase 10.7 - Final full ML unit-test suite" -Arguments @("-m", "unittest", "discover", "-s", ".\ml\tests", "-p", "test_*.py", "-v")

Write-Host "`n=== GENERATED PHASE 10 REPORTS ===" -ForegroundColor Cyan
Get-ChildItem ".\reports\model_comparison" -File |
    Sort-Object Name |
    Select-Object Name, Length |
    Format-Table -AutoSize

Write-Host "`n=== MODEL SELECTION REPORT ===" -ForegroundColor Cyan
Get-Content ".\docs\ml\MODEL_SELECTION_REPORT.md" -Encoding UTF8

Write-Host "`n=== GIT STATUS (NO FILES STAGED) ===" -ForegroundColor Cyan
git status --short

Write-Host "`nPHASE 10 ANALYSIS PIPELINE COMPLETED. Review all generated evidence before staging or committing." -ForegroundColor Green
