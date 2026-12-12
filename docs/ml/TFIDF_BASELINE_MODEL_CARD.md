# SupportIQ — TF-IDF + Logistic Regression Baseline

## Model identity

- Model: TF-IDF + Logistic Regression
- Task: 27-class customer-support intent classification
- Input field: `instruction`
- Target field: `intent`
- Dataset: Bitext synthetic/hybrid customer-support dataset

## Selected configuration

- Word n-gram range: [1, 1]
- Regularization C: 2.0
- Maximum vocabulary features: 100000
- Maximum solver iterations: 2500
- Solver: lbfgs
- Class weighting: none

## Selection methodology

Eight candidate configurations were trained on the training split.

Validation Macro F1 was the primary selection metric. Validation accuracy was the tie-breaker.

The selected pipeline was refitted on training plus validation data. The test set was reserved for final evaluation after model selection.

## Validation metrics

- Accuracy: 0.992175
- Macro Precision: 0.991599
- Macro Recall: 0.990622
- Macro F1: 0.991009
- Weighted F1: 0.992161

## Final test metrics

- Accuracy: 0.992586
- Macro Precision: 0.992544
- Macro Recall: 0.9917
- Macro F1: 0.992009
- Weighted F1: 0.99259

## Latency

- Test prediction latency: 0.005875 ms/sample
- Total test prediction time: 0.014266 seconds

Latency is hardware and environment dependent. It is not a production serving benchmark.

## Reproducibility

- Seed: 42
- scikit-learn: 1.9.1
- Python: 3.13.7 (tags/v3.13.7:bcee1c3, Aug 14 2025, 14:15:11) [MSC v.1944 64 bit (AMD64)]
- Raw dataset SHA256: `6f81102b0100b97b8468eb04368033a23206bf1fde9d53500d5806ec1001a434`

## Limitations

- The source dataset is synthetic/hybrid and is not verified production ticket history.
- Exact normalized duplicate leakage was checked.
- Semantic near-duplicate leakage remains untested.
- This is an intent classifier only.
- Entity extraction and priority assignment are not performed by this model.
- Evaluation does not establish production performance.
- Model confidence calibration has not been evaluated.

## Artifact

Local artifact:

`ml/artifacts/tfidf_logreg_baseline.joblib`

The artifact is excluded from Git. Load only trusted artifacts using a compatible environment and the recorded scikit-learn version.
