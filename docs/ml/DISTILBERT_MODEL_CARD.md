# SupportIQ — DistilBERT Intent Classifier

## Model

- Base checkpoint: `distilbert/distilbert-base-uncased`
- Resolved Hub revision: `12040accade4e8a0f71eabdb258fecc2e7e948be`
- Architecture: DistilBERT sequence classification
- Task: 27-class customer-support intent classification
- Input: `instruction`
- Target: `intent`

The classifier head was initialized for 27 classes and fine-tuned on the SupportIQ prepared dataset.

The train split was used for epoch selection with validation Macro F1. A fresh pretrained initialization was then refitted on train plus validation for the selected number of epochs. The test split was not tokenized for training decisions and was evaluated once after the refit.

## Training configuration

- Epoch limit: 3
- Selected epoch: 3
- Batch size: 4
- Learning rate: 2e-05
- Weight decay: 0.01
- Maximum sequence length: 128
- Optimizer: AdamW
- Scheduler: linear decay with warmup
- Random seed: 42
- Device: cuda
- Epoch-selection training rows: 19418
- Validation rows: 2428
- Final refit rows (train + validation): 21846

## Validation checkpoint selection

The model checkpoint was selected using validation Macro F1. The test split was not used for training, checkpoint selection or hyperparameter decisions.

- Validation accuracy: 0.997529
- Validation Macro F1: 0.997397

## Final test metrics

- Accuracy: 0.999588
- Macro Precision: 0.99963
- Macro Recall: 0.999579
- Macro F1: 0.999602
- Weighted F1: 0.999588
- Test rows: 2428
- Batch-averaged prediction latency: 1.428045 ms/sample

Latency is measured over the test batch on the recorded device and is not a single-request production benchmark.

## Data provenance and limitations

- Source: Bitext synthetic/hybrid customer-support dataset.
- Raw dataset SHA256: `6f81102b0100b97b8468eb04368033a23206bf1fde9d53500d5806ec1001a434`
- Phase 7 manifest SHA256: `4b4ae43149bd42c9779159417ab7dfbcd3b6d64d98e51de7d057f871bc715cd9`
- Exact normalized duplicate separation: verified.
- Semantic near-duplicate analysis: not performed.
- The data is not verified historical production customer-ticket data.
- Confidence calibration has not been evaluated.
- Entity extraction and ticket-priority assignment are outside this model's scope.

## Reproducibility

- Python: 3.13.7 (tags/v3.13.7:bcee1c3, Aug 14 2025, 14:15:11) [MSC v.1944 64 bit (AMD64)]
- PyTorch: 2.14.1+cu130
- Transformers: 5.27.1
- scikit-learn: 1.9.1
- Model artifact directory SHA256: `33068d88da173eacf4a9d3461ad757302ff1f13c7e57b27363a951e61cf5e895`

## Local artifact

`ml/artifacts/distilbert_intent_classifier/`

The local model directory is excluded from Git. Load only trusted model files and use a compatible recorded environment.
