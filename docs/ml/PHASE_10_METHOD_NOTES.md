# Phase 10 Method Notes

## Comparative evaluation

- Both saved test-prediction files are joined by their 1-based `test_row_number` and checked against the `intent` column of the processed `test.csv`.
- The saved `correct` flag is recalculated and validated.
- All metrics use one shared, sorted 27-label set.
- Confusion matrices use actual intents as rows and predicted intents as columns.
- McNemar's exact two-sided binomial test uses paired discordant correctness outcomes.
- Paired bootstrap resamples test rows with replacement and calculates DistilBERT-minus-TF-IDF accuracy and macro-F1 deltas.

## Exact and near-duplicate audit

- Exact normalization matches the Phase 7 normalization convention: Unicode NFKC, casefold and whitespace collapse; punctuation is preserved.
- Lexical candidates use character-boundary TF-IDF n-grams (3–5) and cosine similarity.
- Semantic candidates use the pinned `distilbert/distilbert-base-uncased` checkpoint, masked mean pooling of the last hidden state, L2 normalization and cosine similarity.
- For each split pair, the script emits up to top-k candidate neighbors per query row above the configured threshold.
- Candidate thresholds are screening settings, not empirically validated leakage cutoffs.
- Candidate rows do not contain instruction text. Inspect local split CSVs by split name and 1-based row number.

## Inference benchmark

- TF-IDF is benchmarked on CPU.
- DistilBERT is benchmarked on CPU and, when available, CUDA.
- Timing includes tokenization and model inference.
- CUDA timing calls `torch.cuda.synchronize()` around measured work.
- Single-request percentile latency is calculated from the configured repeated individual requests after warmup.
- Batch throughput runs a deterministic random sample of the held-out test instructions with configured batch sizes and repeated rounds.
- Windows process working set and PyTorch CUDA peak allocated memory are recorded when available.
- Results are local single-process measurements, not API/load tests.

## Selection policy

The generated report is intentionally marked `HUMAN REVIEW REQUIRED`. It does not automatically choose a production model. Final selection must consider data-similarity findings, per-intent errors, paired evaluation, CPU p95 latency, memory, artifact size and the actual deployment environment.

## Manual-review provenance

The project owner accepted 40 assistant-assisted preliminary classifications: 20 semantic and 20 lexical cross-intent candidate pairs.

The accepted classifications consist of 23 possible intent-boundary overlaps, 12 related but distinct requests and 5 uncertain requests.

This review is partial, not independent domain-expert validation. It does not establish confirmed data leakage or authorize automatic dataset deletion or relabelling.
