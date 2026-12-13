# SupportIQ — Phase 10 Model Selection Review

## Decision status

**HUMAN REVIEW REQUIRED — no production model is automatically selected by this report.**

This report consolidates the saved-test comparison, paired statistical analysis,
near-duplicate candidate audit and local inference benchmarks. Similarity
candidates are not proof of leakage; the candidate pairs must be manually
reviewed before concluding that the current test score estimates generalization.

## Dataset and evaluation integrity

- Dataset: Bitext synthetic/hybrid customer-support dataset
- Test rows: 2428
- Intent classes: 27
- Test split SHA256: `e8aa4d14b0c31d3573f3aa7801462b00323d30c4e3d7dc261c71bc947fcc0475`
- Integrity checks passed: 11
- Models were evaluated against aligned row numbers and the actual `intent` values
  from the same processed test split.
- The test split was not used for tuning or retraining in this comparison.

## Held-out test metrics

| Metric | TF-IDF + Logistic Regression | DistilBERT | DistilBERT − TF-IDF |
|---|---:|---:|---:|
| Accuracy | 0.992586 | 0.999588 | 0.007002 |
| Macro Precision | 0.992544 | 0.999630 | 0.007085 |
| Macro Recall | 0.991700 | 0.999579 | 0.007879 |
| Macro F1 | 0.992009 | 0.999602 | 0.007593 |
| Weighted F1 | 0.992590 | 0.999588 | 0.006998 |

## Paired statistical comparison

- TF-IDF-only correct outcomes: 1
- DistilBERT-only correct outcomes: 18
- McNemar exact two-sided p-value: 0.000076
- Paired bootstrap iterations: 2000
- Accuracy delta 95% CI: 0.0037067545304777516 to 0.010708401976935681
- Macro-F1 delta 95% CI: 0.004190592454293568 to 0.011739573699229561

The paired tests quantify differences on this particular held-out test set. They do
not prove that the same ranking will hold on real customer-support traffic.

## Near-duplicate / potential leakage audit

- Exact normalized cross-split overlaps: 0
- Lexical candidate rows: 11140
- Semantic candidate rows: 21063
- Same-intent semantic candidates: 18560
- Different-intent semantic candidates: 2503
- Semantic model revision: `12040accade4e8a0f71eabdb258fecc2e7e948be`
- Manual review status: **partial - 40 assistant-assisted classifications accepted by the project owner; 260 of 300 priority entries remain unreviewed**

The original candidate files contain split names, row numbers, labels and similarity scores. A separate local-only review working copy contains associated instruction text and is excluded from Git.

The project owner accepted 40 assistant-assisted preliminary classifications: the top 20 cross-intent lexical pairs and top 20 cross-intent semantic pairs. Of the 300-row priority sample, 260 entries remain unreviewed. This is not independent domain-expert validation. Similarity candidates remain screening evidence and are not proof of leakage.

## Local inference benchmark

### CPU comparison

| Model | Device | Batch | Single p50 (ms) | Single p95 (ms) | Batch ms/sample | Samples/sec | Process peak RAM (MB, run-cumulative) | GPU peak (MB) | Artifact (MB) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| TF-IDF + Logistic Regression | cpu | 1 | 0.388950 | 0.516060 | 0.387102 | 2583.297745 | 592.023438 | N/A | 0.555610 |
| TF-IDF + Logistic Regression | cpu | 8 | 0.388950 | 0.516060 | 0.054852 | 18231.285759 | 592.023438 | N/A | 0.555610 |
| TF-IDF + Logistic Regression | cpu | 32 | 0.388950 | 0.516060 | 0.018497 | 54121.727621 | 592.023438 | N/A | 0.555610 |
| DistilBERT | cpu | 1 | 9.973650 | 13.408640 | 11.562528 | 86.486881 | 1053.835938 | N/A | 256.180927 |
| DistilBERT | cpu | 8 | 9.973650 | 13.408640 | 8.401086 | 119.039064 | 1053.835938 | N/A | 256.180927 |
| DistilBERT | cpu | 32 | 9.973650 | 13.408640 | 8.768292 | 114.051298 | 1053.835938 | N/A | 256.180927 |

### DistilBERT GPU comparison

| Model | Device | Batch | Single p50 (ms) | Single p95 (ms) | Batch ms/sample | Samples/sec | Process peak RAM (MB, run-cumulative) | GPU peak (MB) | Artifact (MB) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| DistilBERT | cuda | 1 | 3.045550 | 3.505360 | 3.309153 | 303.320185 | 1174.839844 | 295.618652 | 256.180927 |
| DistilBERT | cuda | 8 | 3.045550 | 3.505360 | 0.817127 | 1224.375814 | 1174.839844 | 295.618652 | 256.180927 |
| DistilBERT | cuda | 32 | 3.045550 | 3.505360 | 0.555672 | 1799.622406 | 1174.839844 | 295.618652 | 256.180927 |

Benchmark environment: Windows-11-10.0.26300-SP0; PyTorch 2.14.1+cu130; CUDA runtime 13.0; GPU NVIDIA GeForce RTX 3050 6GB Laptop GPU.

Timing includes tokenization and model inference. GPU timings synchronize CUDA.
This is a local single-process benchmark, not a production API/load test. It does
not include network, request queueing, serialization or concurrent traffic.

## Model-selection considerations

**TF-IDF + Logistic Regression**

- Lightweight CPU-only pipeline and small artifact footprint.
- Strong baseline performance on this dataset.
- Likely simpler and cheaper to deploy and scale.
- Does not provide transformer contextual representations.

**DistilBERT**

- Higher recorded test metrics on this split.
- Requires a substantially larger model artifact and more compute/memory.
- GPU may improve throughput but cannot be assumed available in deployment.
- Its very high score must be interpreted in light of the synthetic/hybrid dataset
  and the pending manual review of semantic-near-duplicate candidates.

## Accepted manual-review sample

- Reviewed candidate records: 40.
- Possible intent-boundary overlaps: 23.
- Related but distinct requests: 12.
- Uncertain refund-related pairs: 5.
- Priority sample records: 300.
- Unreviewed priority sample records: 260.
- Provenance: assistant-proposed preliminary classifications accepted by the project owner.
- Independent domain-expert validation: not performed.
- Confirmed leakage findings: none established by this review.

The invoice-related pairs frequently use interchangeable get, see, find and check wording. The refund-related pairs remain uncertain without additional task context. Opposite account actions and distinct order actions were classified as related but distinct requests.

These classifications do not prove data leakage and do not justify deleting or relabelling records automatically.

The raw instruction-bearing working files remain local-only. The committed decision summary records row references and classifications without source message text.

## Current decision

**No production winner is declared by this generated report.** Before selecting a
model, manually inspect `near_duplicate_pairs.csv` (especially high-similarity
cross-intent candidates), review per-intent performance, compare CPU p95 and memory,
and confirm the target deployment environment's resource constraints.

Potential outcomes include DistilBERT primary, TF-IDF primary, DistilBERT with a
TF-IDF fallback, or retaining both as selectable model options. The final choice
must be recorded by a human reviewer after the audit and deployment constraints
are understood.

## Limitations

- Bitext is a publisher-described synthetic/hybrid dataset, not verified production
  ticket history.
- Similarity thresholds are candidate-generation thresholds, not validated
  leakage boundaries.
- Manual candidate review is partial: 40 assistant-assisted classifications were accepted; the rest of the priority sample and broader candidate pool remain unreviewed.
- Confidence calibration has not been evaluated.
- The benchmark is local and single-process; production API latency is not measured.
- Entity extraction and ticket-priority decisions are outside these classifiers.

## Evidence files

- `reports/model_comparison/integrity_check.json`
- `reports/model_comparison/comparative_metrics.json`
- `reports/model_comparison/comparative_metrics.csv`
- `reports/model_comparison/per_class_comparison.csv`
- `reports/model_comparison/paired_error_analysis.csv`
- `reports/model_comparison/statistical_comparison.json`
- `reports/model_comparison/near_duplicate_summary.json`
- `reports/model_comparison/near_duplicate_pairs.csv`
- `reports/model_comparison/benchmark_results.csv`
- `reports/model_comparison/benchmark_metadata.json`
