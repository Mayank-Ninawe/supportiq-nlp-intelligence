# SupportIQ Data Preparation Methodology

## Objective

Create reproducible train, validation and test datasets for the 27-class customer-support intent classification task.

## Input and target

- Input feature: `instruction`
- Target label: `intent`
- Metadata retained: `category`, `flags`, `response`

The initial classifier must not use `response` or metadata columns as predictive features.

## Raw-data preservation

The downloaded raw CSV is never modified.

The raw CSV remains in:

`data/raw/`

Its SHA256 checksum is recorded in the dataset manifest.

## Cleaning policy

### 1. Required fields

Rows with an empty `instruction` or `intent` are quarantined.

No such rows were observed in the downloaded dataset.

### 2. Exact normalized duplicate handling

Instructions are normalized for duplicate detection using:

- Unicode NFKC.
- Case folding.
- Whitespace collapse.
- Punctuation preservation.

The original instruction text is retained in prepared rows.

### 3. Same-label duplicate groups

When multiple rows share the same normalized instruction and same intent:

- Keep the first source occurrence.
- Quarantine the later occurrences.
- Record the quarantine reason.

### 4. Conflicting-label duplicate groups

When identical normalized instructions map to different intents:

- Quarantine every row in the conflicting group.
- Do not arbitrarily select a target label.

No conflicting groups were detected in this dataset audit.

### 5. Short messages

The 13 messages shorter than 12 characters are retained.

The API's 12-character minimum is a request-validation policy. It is not used as a dataset-cleaning rule.

### 6. Near duplicates

Semantic or fuzzy near-duplicate detection has not been implemented.

The project must not claim complete leakage elimination based solely on exact normalized duplicate checks.

## Split methodology

- Strategy: stratified by intent.
- Random seed: 42.
- Requested proportions: 80% train, 10% validation, 10% test.
- Every intent must appear in all three splits.

Observed split counts:

| Split | Rows |
|---|---:|
| Train | 19,418 |
| Validation | 2,428 |
| Test | 2,428 |
| Total | 24,274 |

All three splits contain all 27 intent classes.

## Leakage verification

The pipeline checks that normalized exact instructions do not overlap between train, validation and test.

Manifest status:

`exact_duplicate_leakage_check = passed`

This does not cover semantic near duplicates, paraphrase leakage or shared response-template leakage.

## Output files

Local-only CSV files:

- `data/processed/train.csv`
- `data/processed/validation.csv`
- `data/processed/test.csv`
- `data/processed/quarantine.csv`

Reproducibility metadata:

- `data/processed/dataset_manifest.json`

Audit summaries:

- `reports/data_audit/dataset_audit.json`
- `reports/data_audit/intent_distribution.csv`
- `reports/data_audit/category_distribution.csv`
- `reports/data_audit/flags_distribution.csv`

## Privacy and version control

Raw and prepared CSV files are excluded from Git.

The pipeline, manifest, audit summaries and documentation may be version-controlled.

## Training boundary

No classifier was trained during this preparation phase.

The TF-IDF + Logistic Regression baseline and fine-tuned DistilBERT experiment belong to a subsequent phase.