# SupportIQ — Phase 9

## Fine-tuned DistilBERT Intent Classifier

### Objective

Train a second, transformer-based 27-class customer-support intent classifier using the Phase 7 prepared train/validation/test datasets.

### Base checkpoint

- Model: `distilbert/distilbert-base-uncased`
- Language: English, uncased
- License: Apache-2.0 (base checkpoint)
- Model revision: resolved from Hugging Face Hub at training time and recorded in metadata.

### Environment isolation

The DistilBERT requirements are separate from the TF-IDF baseline requirements. Install PyTorch first using the official Windows CPU/CUDA selector, then install `ml/requirements-distilbert.txt`.

### Training defaults

- Epoch limit: 3
- Script default batch size: 8
- Recorded training run batch size: 4 (RTX 3050 6GB Laptop GPU)
- Maximum sequence length: 128
- Learning rate: 2e-5
- Weight decay: 0.01
- Warmup ratio: 0.10
- Optimizer: AdamW
- Scheduler: linear with warmup
- Gradient clipping: 1.0
- Seed: 42
- Best checkpoint: validation Macro F1
- Early stopping patience: 2

A selection run trains on the train split and evaluates on validation after each epoch. Validation Macro F1 selects the best epoch count. A fresh model is then initialized and refit on train + validation for that selected number of epochs, matching the TF-IDF baseline final-fit data usage. The test split is not tokenized for training decisions and is used only for final evaluation after refitting.

### Commands

```powershell
$root = "D:\supportiq-nlp-intelligence"
$python = "$root\.venv\Scripts\python.exe"
Set-Location $root

& $python -m unittest discover -s .\ml\tests -p "test_distilbert.py" -v
& $python .\ml\scripts\train_distilbert.py train --seed 42 --epochs 3 --batch-size 4 --max-length 128
& $python .\ml\scripts\train_distilbert.py smoke-test
```

If CUDA out-of-memory occurs with this configuration, retry with `--batch-size 2`. Do not claim GPU training unless `torch.cuda.is_available()` is true and the training log reports a CUDA device.

### Local model artifact

`ml/artifacts/distilbert_intent_classifier/`

The model directory and files are local-only and excluded from Git.

### Evaluation reports

`reports/model_evaluation_distilbert/`

- `training_history.csv`
- `test_metrics.json`
- `per_class_metrics.csv`
- `confusion_matrix.csv`
- `top_confusions.csv`
- `test_predictions.csv`
- `model_metadata.json`

Model card: `docs/ml/DISTILBERT_MODEL_CARD.md`.

### Limitations

- Source data is synthetic/hybrid and not verified production ticket history.
- Semantic near-duplicate leakage has not been tested.
- Confidence calibration is not evaluated.
- Batch-averaged inference latency is not a single-request production benchmark.
- Entity extraction and priority decisions are outside this model's scope.
- Training this model does not register it with the FastAPI inference service.

### Git checkpoint policy

Commit scripts, tests, requirements, evaluation reports, model card and this README. Do not commit model weights, tokenizer artifact directory or prepared/raw CSV data.
