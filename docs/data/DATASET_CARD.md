# SupportIQ Dataset Card

## Dataset identity

- Name: Bitext Customer Support LLM Chatbot Training Dataset
- Publisher/repository: `bitext/Bitext-customer-support-llm-chatbot-training-dataset`
- Official source: https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset
- Source file: `Bitext_Sample_Customer_Support_Training_Dataset_27K_responses-v11.csv`
- Publisher-listed license: `CDLA-Sharing-1.0`
- Dataset type: Hybrid synthetic customer-support data.

## Downloaded source integrity

- Downloaded rows: 26,872
- Downloaded file size: 19,202,474 bytes
- SHA256:

`6f81102b0100b97b8468eb04368033a23206bf1fde9d53500d5806ec1001a434`

The raw CSV is stored locally at:

`data/raw/Bitext_Sample_Customer_Support_Training_Dataset_27K_responses-v11.csv`

The raw source file is not committed to this Git repository.

## Actual CSV schema

The downloaded CSV contains five columns:

| Column | Role |
|---|---|
| `instruction` | Customer message; classifier input |
| `intent` | Intent label; classifier target |
| `category` | Higher-level issue category metadata |
| `flags` | Linguistic annotation metadata |
| `response` | Associated response text; excluded from intent-classifier input |

## Observed labels

- Unique intents: 27
- Unique categories: 11

The project uses the observed downloaded CSV as the source of truth rather than hard-coding category counts from external viewer metadata.

## Intended project use

The initial supervised classification task is:

- Input: `instruction`
- Target: `intent`
- Model A: TF-IDF + Logistic Regression
- Model B: fine-tuned DistilBERT

`category`, `flags` and `response` are not classifier input features in this baseline task.

## Entity placeholder limitations

The source contains nine types of placeholders inside instructions, including order numbers, person names, refund amounts and account details.

These placeholders can support future extraction experiments. Their presence does not establish token-level BIO annotations or a validated NER training dataset.

## Dataset limitations

- The publisher describes the dataset as hybrid synthetic data; it must not be represented as verified historical production customer tickets.
- Synthetic examples may not represent the full diversity of real customer language.
- Exact duplicate removal does not establish that semantic near-duplicate leakage is absent.
- The dataset is English-language; multilingual performance is not established.
- No real-world production performance claim follows from this dataset alone.

## License and attribution

The publisher lists `CDLA-Sharing-1.0`.

Source/license information:
- Dataset: https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset
- License: https://cdla.dev/sharing-1-0/

Review the applicable license obligations before redistributing the source or derivative dataset files. The raw CSV and prepared CSV splits remain excluded from this repository.

## Reproducibility

The source checksum, cleaning counts, split seed and per-split intent distributions are recorded in:

`data/processed/dataset_manifest.json`

The audit summaries are stored in:

`reports/data_audit/`