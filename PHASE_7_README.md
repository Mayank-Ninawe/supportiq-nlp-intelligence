# SupportIQ — Phase 7

## Dataset Acquisition, Inspection and Preparation

### Objective

Acquire the selected Bitext dataset, inspect its actual contents, audit data quality and produce reproducible stratified datasets for future intent-classification experiments.

### Implemented pipeline

`ml/scripts/dataset_pipeline.py`

Commands:

```powershell
$root = "D:\supportiq-nlp-intelligence"
$python = "$root\.venv\Scripts\python.exe"

Set-Location $root

& $python .\ml\scripts\dataset_pipeline.py download
& $python .\ml\scripts\dataset_pipeline.py audit
& $python .\ml\scripts\dataset_pipeline.py prepare --seed 42
```

### Verified source data

- Raw rows: 26,872
- Intents: 27
- Categories: 11
- Missing values: 0
- Exact normalized duplicate groups: 1,187
- Extra same-label duplicate rows: 2,598
- Conflicting duplicate groups: 0
- Short messages retained: 13
- Entity placeholder types: 9
- Unique flag combinations: 394

### Prepared datasets

| Split | Rows |
|---|---:|
| Train | 19,418 |
| Validation | 2,428 |
| Test | 2,428 |

All splits contain all 27 intents.

### Cleaning decisions

- Preserve the original raw CSV.
- Quarantine missing required fields.
- Deduplicate exact normalized same-label messages.
- Quarantine entire conflicting-label duplicate groups.
- Retain messages shorter than 12 characters.
- Verify exact normalized duplicate separation across splits.
- Do not claim semantic near-duplicate detection.

### Important files

- `docs/data/DATASET_CARD.md`
- `docs/data/DATA_QUALITY_REPORT.md`
- `docs/data/DATA_PREPARATION.md`
- `reports/data_audit/dataset_audit.json`
- `reports/data_audit/intent_distribution.csv`
- `reports/data_audit/category_distribution.csv`
- `reports/data_audit/flags_distribution.csv`
- `data/processed/dataset_manifest.json`

### Local-only files

The following must remain excluded from Git:

- `data/raw/*.csv`
- `data/processed/train.csv`
- `data/processed/validation.csv`
- `data/processed/test.csv`
- `data/processed/quarantine.csv`

### Explicitly out of scope

- Model training.
- Hyperparameter tuning.
- Model evaluation.
- Semantic near-duplicate detection.
- Token-level NER annotation.
- Production deployment.

### Completion gate

- Dataset source and checksum documented.
- Cleaning and split policy documented.
- Manifest counts reconcile with CSV rows.
- Every split includes all 27 intents.
- Exact duplicate leakage check passes.
- Deterministic regeneration verified.
- Raw and prepared CSV files remain Git-ignored.
- Documentation and audit reports committed and pushed.