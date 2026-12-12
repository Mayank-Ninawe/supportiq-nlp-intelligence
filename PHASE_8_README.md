# SupportIQ — Phase 8

## TF-IDF + Logistic Regression Baseline

### Objective

Train and evaluate the first real customer-support intent classification model.

### Dataset

- Source: Bitext synthetic/hybrid support dataset.
- Original rows: 26,872.
- Prepared rows: 24,274.
- Intent classes: 27.
- Training: 19,418.
- Validation: 2,428.
- Test: 2,428.

### Model

TF-IDF Vectorizer + Logistic Regression.

Selected configuration:

- Word n-gram range: (1, 1).
- Logistic Regression C: 2.0.
- Solver: lbfgs.
- Maximum features: 100,000.
- Maximum iterations: 2,500.
- Class weighting: none.
- Random seed: 42.

### Candidate selection

Eight candidate configurations were compared.

- Four C values: 0.5, 1.0, 2.0 and 4.0.
- Two word n-gram settings: unigram and unigram plus bigram.
- Selection metric: validation Macro F1.
- Tie-breaker: validation accuracy.

All eight candidate configurations converged successfully.

Selected validation metrics:

- Accuracy: 99.2175%.
- Macro F1: 99.1009%.

The selected model was refitted on train plus validation data before final test evaluation.

### Final test results

Test size: 2,428 records.

| Metric | Score |
|---|---:|
| Accuracy | 99.2586% |
| Macro Precision | 99.2544% |
| Macro Recall | 99.1700% |
| Macro F1 | 99.2009% |
| Weighted F1 | 99.2590% |

### Error analysis

The largest observed confusion was:

- create_account predicted as delete_account: 5 records.

Other repeated confusions included:

- cancel_order versus change_order.
- get_invoice versus check_invoice.
- get_refund versus track_refund.

The lowest observed per-class F1 was 96.51% for create_account.

### Artifact

Local model:

`ml/artifacts/tfidf_logreg_baseline.joblib`

The saved artifact was successfully loaded and used for a local inference smoke test.

Example:

Input: `I need help tracking my order`

Observed prediction: `track_order`

Artifact SHA256 was verified against the recorded model metadata.

The artifact remains excluded from Git.

### Evaluation outputs

`reports/model_evaluation/`

- `validation_candidate_results.csv`
- `test_metrics.json`
- `per_class_metrics.csv`
- `classification_summary.csv`
- `confusion_matrix.csv`
- `top_confusions.csv`
- `test_predictions.csv`
- `model_metadata.json`

Model card:

`docs/ml/TFIDF_BASELINE_MODEL_CARD.md`

### Limitations

- Source data is synthetic/hybrid, not verified production ticket history.
- Semantic near-duplicate leakage has not been tested.
- Reported prediction latency is batch-based, not a single-request API benchmark.
- Confidence calibration has not been evaluated.
- Entity extraction and ticket priority are not implemented by this classifier.
- The model is not registered with the FastAPI inference endpoint.

### Reproducibility

Training command:

```powershell
$root = "D:\supportiq-nlp-intelligence"
$python = "$root\.venv\Scripts\python.exe"

Set-Location $root

& $python .\ml\scripts\train_tfidf_baseline.py train --seed 42 --max-iter 2500 --max-features 100000
```

The final test set was used only after candidate selection. It must not be used for hyperparameter tuning.

### Phase 8 completion status

- Candidate tuning completed.
- Final test evaluation completed.
- All 27 intent classes evaluated.
- Model serialization completed.
- Artifact checksum verified.
- Model card generated.