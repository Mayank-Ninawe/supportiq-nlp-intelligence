<div align="center">

# SUPPORTIQ

### CUSTOMER SIGNAL INTELLIGENCE

**Make every support signal legible.**

An explainable NLP workspace that turns a single customer-support message into intent predictions, source-linked extraction evidence, a business category, a rule-based priority, and an explicit review state.

[**Open the live workbench ↗**](https://supportiq-nlp-intelligence.vercel.app/) · [API](https://supportiq-api-mayank.onrender.com/) · [API docs](https://supportiq-api-mayank.onrender.com/docs) · [GitHub repository](https://github.com/Mayank-Ninawe/supportiq-nlp-intelligence)

</div>

---

![SupportIQ Ticket Workbench](assets/readme/workbench-preview.webp)

<sub>Current Ticket Workbench interface · supplied project screenshot</sub>

## 01 · At a glance

| | |
|---|---|
| **Product** | SupportIQ — Customer Signal Intelligence |
| **Primary users** | Customer-support agents and support analysts |
| **Problem type** | English-language, single-ticket analysis |
| **Classifier approaches** | TF-IDF + Logistic Regression; fine-tuned DistilBERT |
| **Additional intelligence** | Deterministic extraction and manually authored business-policy rules |
| **Frontend** | Next.js, React, TypeScript, Three.js / React Three Fiber |
| **API** | Python, FastAPI, Pydantic |
| **Current inference runtime** | NumPy TF-IDF and DistilBERT INT8 ONNX Runtime on CPU |
| **Hosting** | Vercel frontend · Render API · Hugging Face model assets |
| **Release branch** | `deploy/render-free-fastapi` |

> **Scope statement:** SupportIQ is an analytical decision-support prototype, not a chatbot, CRM, ticketing system, payment processor, or autonomous customer-action agent. It does not create tickets, contact customers, change accounts, issue refunds, or execute business actions.

## 02 · Live application

- **Frontend:** [https://supportiq-nlp-intelligence.vercel.app/](https://supportiq-nlp-intelligence.vercel.app/)
- **Backend root:** [https://supportiq-api-mayank.onrender.com/](https://supportiq-api-mayank.onrender.com/)
- **Interactive API documentation:** [https://supportiq-api-mayank.onrender.com/docs](https://supportiq-api-mayank.onrender.com/docs)
- **OpenAPI schema:** [https://supportiq-api-mayank.onrender.com/openapi.json](https://supportiq-api-mayank.onrender.com/openapi.json)
- **Source repository:** [Mayank-Ninawe/supportiq-nlp-intelligence](https://github.com/Mayank-Ninawe/supportiq-nlp-intelligence)
- **Deployed inference assets:** [Mayank2219/supportiq-browser-models](https://huggingface.co/Mayank2219/supportiq-browser-models)

The live interface accepts a customer message, lets the user choose TF-IDF, DistilBERT, or both, and submits the message to the configured FastAPI service only when analysis is requested.

## 03 · Motivation, aim and objectives

### Motivation

Customer-support messages arrive as unstructured natural language. A support analyst must interpret the customer's intent, identify useful references and amounts, recognise relevant issue signals, and decide whether a case needs closer attention. Those elements are related, but they are not the same prediction problem.

SupportIQ was designed to make that first-pass interpretation more structured and reviewable. It separates learned intent classification from deterministic extraction and explicit business-policy rules so that users can inspect the evidence and understand where a result came from.

This is the project's design rationale; it is **not** a claim based on a measured study of production support teams.

### Aim

Build an end-to-end NLP platform for understanding unstructured customer-support messages and presenting a structured, explainable view to support agents and analysts.

### Objectives

1. Classify a message into one of 27 customer-support intent labels.
2. Compare a traditional TF-IDF + Logistic Regression baseline with a fine-tuned DistilBERT classifier.
3. Extract configured business-object mentions and structured information from the original message.
4. Refine an intent conservatively when configured textual evidence supports a candidate already present in the model's top-k predictions.
5. Map the final intent to a manually authored SupportIQ issue category.
6. Apply a deterministic P1–P4 priority policy and explain the rule and evidence that triggered it.
7. Flag disagreement, ambiguity, low ranking margin, unmapped cases, and configured high-risk cases for human review.
8. Expose the workflow through a typed REST API and an interactive web workbench.

### Intended scope

The implemented workflow is English-language and single-ticket. Ticket history, authentication, CRM integrations, durable ticket storage, and multilingual production support are outside the current scope.

## 04 · What the system does

### A. Intent classification

Two model approaches are available:

- **TF-IDF + Logistic Regression** — the traditional machine-learning baseline.
- **Fine-tuned DistilBERT** — the contextual transformer classifier.

The workbench supports `tfidf`, `distilbert`, and `both`. In comparison mode, the application can show both providers' outputs and identify agreement or disagreement. The reported model scores are **uncalibrated ranking probabilities**. They must not be presented as calibrated confidence or certainty.

### B. Information extraction

The extraction service is deterministic and rule-based. It returns matched text and offsets against the original message.

| Extraction group | Current behaviour |
|---|---|
| Business objects | Configured aliases for payments, transactions, refunds, orders, invoices, cards, bank accounts, shipping addresses and delivery/package references are mapped to canonical object labels. |
| Structured slots | Explicitly labelled transaction/payment IDs, order IDs and invoice IDs; currency-tagged amounts; and supported explicit dates. |
| Textual signals | Configured lexical evidence such as duplicate charges, pending payments/refunds, delivery delay, order tracking, account access issues, unauthorised access and cancellation requests. |

Important extractor boundaries:

- IDs are extracted only when introduced by configured labels; arbitrary unlabelled numbers are not treated as IDs.
- Long digit-only or separator-only candidates with 13–19 digits are skipped as a conservative privacy guard.
- Payment-card and bank-account numbers are not extracted.
- Amount extraction requires a supported currency marker or code (INR, USD, EUR or GBP).
- Dates require a four-digit year. Numeric dates are interpreted day-first (`DD/MM/YYYY`).
- Returned offsets are zero-based Python Unicode-codepoint positions in the exact original input.
- A lexical signal only records that a configured phrase/pattern matched. It is not, by itself, proof of the event, its polarity, severity or urgency.

**Extractor version:** `rules-v1.0.0`.

### C. Business-intelligence decision layer

The decision layer combines classifier output with extraction evidence. It can return:

- model predictions and model agreement;
- selected/base/refined/final intent;
- issue category and the mapping used;
- signal assessments (`active`, `negated` or `resolved`) with bounded lexical context reasons;
- priority, rule identifier, explanation and supporting evidence;
- decision reasons and `needs_review` reasons.

Intent refinement is deliberately conservative: a configured active signal can suggest a target only when that target is already present in the selected model's top-k candidates (or the combined candidate set used for request-scoped consensus). If multiple different targets are supported, the base intent is retained and review is requested.

**Versioned policy identifiers:**

- Business policy: `business-policy-v1.0.0`
- SupportIQ category taxonomy: `support-categories-v1.0.0`
- Extractor: `rules-v1.0.0`

The 27 intent labels map to 11 manually authored SupportIQ issue categories. This category taxonomy is a product/business mapping; it is not a category classifier learned from the dataset.

### D. Priority policy v1

| Priority | Rule | Configured trigger |
|---|---|---|
| **P1** | `PRI-SECURITY-001` | Active `UNAUTHORIZED_ACCESS` signal. It indicates a possible account-security event and requires urgent human verification; it is not confirmation of account compromise. |
| **P2** | `PRI-FINANCIAL-001` | Active `DUPLICATE_CHARGE`, `PAYMENT_PENDING` or `REFUND_PENDING` evidence. |
| **P2** | `PRI-FULFILMENT-001` | Active `DELIVERY_DELAY` or `ACCOUNT_ACCESS_ISSUE` evidence. |
| **P4** | `PRI-INFORMATIONAL-001` | Configured informational intents: `check_payment_methods`, `check_refund_policy`, `delivery_options` or `newsletter_subscription`, when no higher-priority active trigger applies. |
| **P3** | `PRI-DEFAULT-001` | Routine fallback when no higher-priority rule applies. |

This is a deterministic, manually authored policy. The system does not generate a numeric priority score, and the classifier does not predict P1–P4. Only configured active signals can trigger signal-based priority; bounded negation and resolution cues can change a signal's assessment. Complex language can still require human interpretation.

### E. Human review

The current policy can request review for:

- model disagreement;
- no unambiguous selected intent;
- a low uncalibrated ranking margin (configured threshold: `0.05`);
- a signal refinement target missing from model top-k;
- multiple competing refinement targets;
- an unmapped intent;
- a P1 security signal.

A `needs_review` result is a deliberate part of the design, not a system failure. The result is analytical guidance; a human remains responsible for decisions and actions.

## 05 · System architecture

```mermaid
flowchart TD
    A[Support agent] --> B[Next.js Workbench]
    B -->|HTTPS JSON request| C[FastAPI API]
    C --> D[Model registry]
    D --> E[TF-IDF + Logistic Regression<br/>NumPy CPU runtime]
    D --> F[Fine-tuned DistilBERT<br/>INT8 ONNX CPU runtime]
    C --> G[Rule-based information extraction]
    C --> H[Intent refinement and category mapping]
    C --> I[Versioned priority and review policy]
    E --> H
    F --> H
    G --> H
    H --> I
    I --> J[Structured decision response]
    J --> B
    K[Hugging Face Hub<br/>pinned model assets] -->|Docker image build download| D
```

### Component responsibilities

| Component | Responsibility | Main implementation |
|---|---|---|
| Frontend | Message input, model selection, result presentation and Signal Prism visual | `frontend/` |
| API | Request validation, provider orchestration, typed responses and operational metadata | `backend/app/main.py`, `backend/app/api/` |
| Model registry | Load and call the selected model provider(s) | `backend/app/services/model_registry.py`, `model_registry_free.py` |
| Extraction | Preserve source spans for configured business objects, slots and signals | `backend/app/services/extraction_service.py` |
| Decision engine | Intent selection/refinement, category mapping, priority and review policy | `backend/app/services/decision_service.py` |
| Model/evaluation research | Training scripts, validation, reports and model comparison | `ml/`, `reports/`, `docs/ml/` |
| Model assets | Versioned inference assets downloaded at backend image build | `deployment/free/fetch_assets.py` |

The Signal Prism is an interactive explanatory UI visual for the three conceptual stages—Intent, Details and Priority. It is not a visualisation of embeddings, hidden Transformer attention, model confidence, or a prediction generated by the 3D scene.

## 06 · Dataset and preparation

### Dataset source

- **Dataset:** [Bitext Customer Support LLM Chatbot Training Dataset](https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset)
- **Publisher/repository:** `bitext/Bitext-customer-support-llm-chatbot-training-dataset`
- **Source file:** `Bitext_Sample_Customer_Support_Training_Dataset_27K_responses-v11.csv`
- **Publisher-listed licence:** [CDLA-Sharing-1.0](https://cdla.dev/sharing-1-0/)
- **Observed raw rows:** 26,872
- **Observed source columns:** `instruction`, `intent`, `category`, `flags`, `response`
- **Observed intents:** 27
- **Observed dataset categories:** 11

The publisher describes the dataset as **hybrid synthetic data**. It is not verified historical customer-support traffic and must not be described as a production-ticket dataset.

### Feature and target definition

- Input feature: `instruction`
- Classification target: `intent`
- Retained metadata: `category`, `flags`, `response`
- `category`, `flags` and `response` are not predictive features in the initial intent-classification task.

### Cleaning and splitting

1. Preserve the original raw CSV and its SHA-256 checksum.
2. Quarantine rows with an empty `instruction` or `intent` (none were observed in this audit).
3. Detect exact duplicates after Unicode NFKC normalisation, case-folding and whitespace collapse; punctuation is preserved.
4. For same-intent duplicate groups, retain the first source occurrence and quarantine later occurrences.
5. Quarantine all rows in a conflicting-label exact duplicate group rather than choosing a label arbitrarily.
6. Keep short messages in the ML dataset; the API's request-length validation is a separate product rule.
7. Stratify by intent with random seed `42`, using requested proportions of 80% train, 10% validation and 10% test.

| Prepared split | Rows |
|---|---:|
| Train | 19,418 |
| Validation | 2,428 |
| Test | 2,428 |
| **Total prepared** | **24,274** |

The original 26,872 rows contained 2,598 later exact-duplicate rows that were quarantined. All 27 intent classes appear in each split. The recorded exact-normalised cross-split overlap check passed with zero overlaps.

**Near-duplicate caution:** lexical and semantic similarity candidate screening was performed later, but candidate similarity is not proof of leakage. Only 40 assistant-assisted preliminary classifications from a 300-record priority sample were accepted for review; 260 priority-sample records remained unreviewed. Independent domain-expert validation was not performed, and no confirmed leakage count was established.

The raw CSV and prepared split CSVs are intentionally not committed to this Git repository. See `docs/data/` and `reports/data_audit/` for the recorded methodology and audit summaries.

## 07 · Model development

### Model A — TF-IDF + Logistic Regression

- Task: 27-class intent classification.
- Word n-gram range: `[1, 1]`.
- Logistic Regression regularisation `C`: `2.0`.
- Maximum vocabulary features: `100000`.
- Maximum solver iterations: `2500`.
- Solver: `lbfgs`.
- Class weighting: none.
- Eight candidate configurations were assessed; validation Macro F1 was the primary selection metric and validation accuracy the tie-breaker.
- The selected pipeline was refitted on train + validation; the test split was reserved for final evaluation.

### Model B — Fine-tuned DistilBERT

- Base checkpoint: [`distilbert/distilbert-base-uncased`](https://huggingface.co/distilbert/distilbert-base-uncased).
- Resolved base-checkpoint revision: `12040accade4e8a0f71eabdb258fecc2e7e948be`.
- Architecture: DistilBERT sequence classification with a 27-class classifier head.
- Selected epoch: `3` (epoch limit: 3).
- Batch size: `4`.
- Learning rate: `2e-5`.
- Weight decay: `0.01`.
- Maximum sequence length: `128`.
- Optimizer: AdamW.
- Scheduler: linear decay with warmup.
- Random seed: `42`.
- Training device recorded in the model card: CUDA.
- Epoch selection used validation Macro F1. A fresh pretrained initialisation was refitted on train + validation; the test split was used once for final evaluation.

Training and evaluation scripts are in `ml/scripts/`; model cards are in `docs/ml/`.

## 08 · Evaluation results

The following figures are the saved held-out test results on the **2,428-row Bitext synthetic/hybrid test split**, across 27 intent classes. They are dataset-specific experimental results, not measured production performance.

| Metric | TF-IDF + Logistic Regression | Fine-tuned DistilBERT |
|---|---:|---:|
| Accuracy | **99.2586%** | **99.9588%** |
| Macro Precision | 99.2544% | 99.9630% |
| Macro Recall | 99.1700% | 99.9579% |
| Macro F1 | **99.2009%** | **99.9602%** |
| Weighted F1 | 99.2590% | 99.9588% |
| Test rows | 2,428 | 2,428 |
| Intent classes | 27 | 27 |

### Paired comparison evidence

- McNemar exact two-sided p-value: `0.000076`.
- Paired bootstrap iterations: `2,000`.
- DistilBERT − TF-IDF accuracy difference: 95% CI `+0.3707` to `+1.0708` percentage points.
- DistilBERT − TF-IDF Macro F1 difference: 95% CI `+0.4191` to `+1.1739` percentage points.

These paired results describe the observed held-out split. They do not establish that the same model ranking will hold on real customer-support traffic.

### Local inference benchmark (not API latency)

The checked-in benchmark records a Windows 11, single-process local run. It sampled 512 test rows, used 10 warm-up requests and 100 repeated single-request measurements. The DistilBERT GPU measurements used an NVIDIA GeForce RTX 3050 6GB Laptop GPU. Timings include tokenisation and model inference.

| Model | Device | Single-request p50 | Single-request p95 |
|---|---|---:|---:|
| TF-IDF + Logistic Regression | CPU | 0.389 ms | 0.516 ms |
| DistilBERT | CPU | 9.974 ms | 13.409 ms |
| DistilBERT | CUDA (RTX 3050 6GB Laptop GPU) | 3.046 ms | 3.505 ms |

These are hardware- and software-specific local measurements. They are **not** Render API response times, concurrent-load measurements, or a production SLA.

### Model-selection status

<blockquote>

**HUMAN REVIEW REQUIRED — no production model winner is declared.**

</blockquote>

Although DistilBERT recorded higher metrics on this test split, the project does not automatically promote it as the production winner. The dataset is synthetic/hybrid, the near-duplicate review is partial, confidence calibration has not been evaluated, and the local benchmark is not a production load test. Both model providers remain selectable in the application.

Primary evidence: `reports/model_comparison/comparative_metrics.json`, `reports/model_comparison/model_selection_summary.json`, `reports/model_comparison/benchmark_metadata.json`, and `docs/ml/MODEL_SELECTION_REPORT.md`.

## 09 · API surface

The backend exposes the following routes. `/docs` provides the generated interactive API documentation.

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/` | Service identity and process status |
| `GET` | `/health/live` | Process liveness |
| `GET` | `/health/ready` | API readiness and capability summary |
| `GET` | `/api/v1/health` | Model runtime health |
| `GET` | `/api/v1/model-info` | Model-provider availability, versions and device |
| `GET` | `/api/v1/capabilities` | Backend module and endpoint inventory |
| `GET` | `/api/v1/taxonomy` | Intent labels, issue categories and priority levels |
| `GET` | `/api/v1/decision-policy` | Versioned category, refinement, priority and review rules |
| `GET` | `/api/v1/metrics` | Published Phase 10 model-selection summary |
| `GET` | `/api/v1/examples` | Curated API example catalogue status (currently pending) |
| `POST` | `/api/v1/analyze` | Intent classification only |
| `POST` | `/api/v1/extract` | Business-object, slot and lexical-signal extraction |
| `POST` | `/api/v1/decide` | Full classification, extraction, refinement, category, priority and review result |

### Example decision request

```http
POST /api/v1/decide
Content-Type: application/json
```

```json
{
  "text": "I was charged twice for order ORD-7788 and my refund is still pending.",
  "model": "both"
}
```

`model` accepts `tfidf`, `distilbert` or `both`. When both models disagree, an unambiguous final intent is not silently invented; the response can remain unresolved and require review. An explicitly supplied `decision_model` is request-scoped and does not declare a global production winner.

The API uses typed request/response schemas, a common structured error envelope and request identifiers. The backend also emits operational response headers such as `X-Request-ID` and `X-Process-Time-Ms`.

## 10 · Deployment architecture

```text
Visitor's browser
      |
      v
Vercel — Next.js frontend
      |
      | NEXT_PUBLIC_SUPPORTIQ_API_URL (HTTPS)
      v
Render — FastAPI backend
      |
      | model assets fetched at Docker image build
      v
Hugging Face Hub — public, pinned inference assets
```

### Frontend

- Hosting: Vercel.
- Project root: `frontend/`.
- Framework: Next.js `16.5.1`.
- React: `19.3.1`.
- TypeScript, Tailwind CSS `4.3.3`, Three.js `0.187.0`, React Three Fiber, Drei, GSAP `3.15.1` and Motion.
- Package manager: pnpm `10.18.0`.

### Backend

- Hosting: Render.
- Container definition: `deployment/free/Dockerfile`.
- Runtime base image: `python:3.12-slim`.
- One Uvicorn worker is configured.
- Runtime dependencies: FastAPI, Uvicorn, Pydantic, NumPy, ONNX Runtime and Hugging Face `tokenizers`.
- Runtime mode: `SUPPORTIQ_RUNTIME_MODE=free_onnx`.

The free runtime uses a NumPy implementation of the TF-IDF pipeline and CPU ONNX Runtime for the DistilBERT INT8 model. It does not load PyTorch/Transformers into the deployed inference image.

### Model-asset delivery

- Public model repository: [Mayank2219/supportiq-browser-models](https://huggingface.co/Mayank2219/supportiq-browser-models).
- Pinned asset revision: `1f905a5b644e9890058bb48c5471f21c3ab8562d`.
- DistilBERT deployment artifact: dynamic INT8 ONNX.
- The Docker build downloads a manifest, model, tokenizer, configuration, labels and TF-IDF JSON export.
- The fetch script verifies SHA-256 hashes for the ONNX model, tokenizer and TF-IDF export and checks label/configuration consistency before installing the assets into the image.
- Model binaries are not committed to Git and are not shipped to the browser bundle.
- The current public model-asset fetch path does not require a Hugging Face runtime token.

### Environment variables

| Variable | Set on | Purpose |
|---|---|---|
| `NEXT_PUBLIC_SUPPORTIQ_API_URL` | Vercel | Public HTTPS base URL of the FastAPI service. Current deployment: `https://supportiq-api-mayank.onrender.com`. |
| `SUPPORTIQ_CORS_ORIGINS` | Render | Comma-separated exact browser origins allowed by the API, including the Vercel production origin. Wildcard `*` is rejected. |
| `SUPPORTIQ_RUNTIME_MODE` | Backend container | Selects the lightweight runtime; the Dockerfile sets `free_onnx`. |

`NEXT_PUBLIC_SUPPORTIQ_API_URL` is browser-visible configuration, not a secret. Do not put Hugging Face tokens, Render credentials or other secrets into frontend environment variables or Git.

## 11 · Run locally

The commands below use the repository's lightweight deployment runtime so the local API can use the same NumPy/ONNX asset format as the free hosted container. Run them from the repository root in PowerShell.

### Backend

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r deployment\free\requirements.txt
.\.venv\Scripts\python.exe deployment\free\fetch_assets.py

$env:SUPPORTIQ_RUNTIME_MODE = "free_onnx"
$env:PYTHONPATH = (Join-Path (Get-Location) "backend")
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```

The asset-fetch script downloads the immutable revision declared in `deployment/free/fetch_assets.py` into `backend/runtime_assets/`. The raw training dataset is not required for inference.

### Frontend

Open a second PowerShell terminal:

```powershell
Set-Location .\frontend
pnpm install --frozen-lockfile
$env:NEXT_PUBLIC_SUPPORTIQ_API_URL = "http://127.0.0.1:8000"
pnpm dev
```

Open [http://localhost:3000](http://localhost:3000).

### Useful checks

From `frontend/`:

```powershell
pnpm lint
pnpm build
```

From `backend/` (with the backend test dependencies installed):

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```

## 12 · Repository map

```text
.
├── frontend/                  # Next.js application and 3D workbench
├── backend/
│   ├── app/
│   │   ├── api/                # FastAPI routers and endpoints
│   │   ├── schemas/            # Typed request/response contracts
│   │   └── services/           # Inference, extraction, decisions and metrics
│   └── tests/                  # Backend contract and regression tests
├── ml/
│   ├── scripts/                # Dataset pipeline, training and evaluation tools
│   └── tests/                  # ML regression tests
├── configs/                    # Reserved configuration areas
├── contracts/                  # Shared project contracts
├── docs/
│   ├── architecture/           # Architecture notes
│   ├── data/                   # Dataset card and preparation evidence
│   ├── design/                 # UI, brand, accessibility and motion specifications
│   ├── integration/            # Full-stack integration notes
│   ├── ml/                     # Model cards and methodology
│   └── project/                # Project overview
├── reports/
│   ├── data_audit/             # Dataset audit outputs
│   ├── model_comparison/       # Comparative evaluation and selection evidence
│   └── model_evaluation*/      # Model evaluation outputs
└── deployment/
    └── free/                   # Lightweight Docker runtime and pinned asset fetcher
```

Large model binaries, raw/prepared CSV datasets, secrets and local-only review working files are intentionally excluded from Git.

## 13 · Current limitations and responsible use

- The source training dataset is publisher-described synthetic/hybrid data, not verified production support traffic.
- Model scores are uncalibrated ranking probabilities; calibration has not been evaluated.
- Similarity review is partial and assistant-assisted; independent domain-expert validation has not been completed.
- Signal polarity/resolution assessment uses bounded lexical context rules, not full semantic understanding. Negation, coreference, sarcasm and complex clauses can be missed.
- Priority and category are manually authored policy outputs, not learned classifier outputs. They require domain-owner validation before operational use.
- The application has no authentication, durable rate limiting, database, ticket persistence or CRM integration.
- Customer messages are processed for the requested analysis; the API layers are not designed as a customer-record storage system. Do not submit real customer records, payment details, passwords or other sensitive personal information to this public demo.
- The application is not approved for production processing of customer-support PII. Add access control, abuse prevention, privacy review, security review and domain validation before any real customer deployment.
- Free hosting is intended for a public portfolio/demo workload, not a high-availability service or production SLA.

## 14 · Documentation index

| Topic | Repository document |
|---|---|
| Project aim and scope | [`docs/project/PROJECT_OVERVIEW.md`](docs/project/PROJECT_OVERVIEW.md) |
| Architecture | [`docs/architecture/SYSTEM_ARCHITECTURE.md`](docs/architecture/SYSTEM_ARCHITECTURE.md) |
| Dataset provenance | [`docs/data/DATASET_CARD.md`](docs/data/DATASET_CARD.md) |
| Data preparation | [`docs/data/DATA_PREPARATION.md`](docs/data/DATA_PREPARATION.md) |
| Data quality | [`docs/data/DATA_QUALITY_REPORT.md`](docs/data/DATA_QUALITY_REPORT.md) |
| TF-IDF model card | [`docs/ml/TFIDF_BASELINE_MODEL_CARD.md`](docs/ml/TFIDF_BASELINE_MODEL_CARD.md) |
| DistilBERT model card | [`docs/ml/DISTILBERT_MODEL_CARD.md`](docs/ml/DISTILBERT_MODEL_CARD.md) |
| Model comparison and selection caveats | [`docs/ml/MODEL_SELECTION_REPORT.md`](docs/ml/MODEL_SELECTION_REPORT.md) |
| Information extraction | [`docs/ml/PHASE_11_INFORMATION_EXTRACTION.md`](docs/ml/PHASE_11_INFORMATION_EXTRACTION.md) |
| Business-intelligence policy | [`docs/ml/PHASE_12_BUSINESS_INTELLIGENCE.md`](docs/ml/PHASE_12_BUSINESS_INTELLIGENCE.md) |
| Backend API | [`docs/backend/PHASE_13_FASTAPI_BACKEND.md`](docs/backend/PHASE_13_FASTAPI_BACKEND.md) |
| Full-stack integration | [`docs/integration/PHASE_14_FULLSTACK_INTEGRATION.md`](docs/integration/PHASE_14_FULLSTACK_INTEGRATION.md) |
| UI/UX specification | [`docs/design/UI_UX_SPECIFICATION.md`](docs/design/UI_UX_SPECIFICATION.md) |
| Workbench specification | [`docs/design/WORKBENCH_SPEC.md`](docs/design/WORKBENCH_SPEC.md) |
| Brand guidelines | [`docs/design/BRAND_GUIDELINES.md`](docs/design/BRAND_GUIDELINES.md) |
| Signal Prism implementation | [`docs/design/SIGNAL_PRISM_IMPLEMENTATION.md`](docs/design/SIGNAL_PRISM_IMPLEMENTATION.md) |
| Free backend Docker runtime | [`deployment/free/Dockerfile`](deployment/free/Dockerfile) |
| Pinned model asset fetcher | [`deployment/free/fetch_assets.py`](deployment/free/fetch_assets.py) |

> **Deployment documentation note:** `docs/deployment/PHASE_15_PRODUCTION_DEPLOYMENT.md` describes an earlier private-model-repository and persistent-disk topology. The deployed branch now uses the `deployment/free/` ONNX runtime, a public pinned Hugging Face asset repository, and the Vercel + Render deployment URLs listed above. Do not use the legacy Phase 15 instructions as the current deployment recipe without reconciling them with the actual deployment files.

## 15 · Conclusion

SupportIQ demonstrates an end-to-end, inspectable workflow that combines two learned intent classifiers with deterministic extraction and a versioned business-policy layer. Its central engineering choice is to keep those responsibilities separate: model predictions are visible as model outputs, extracted spans remain tied to the customer's original words, policy decisions carry rule identifiers and evidence, and ambiguous cases can be escalated for human review.

The held-out experiment results are strong on the selected synthetic/hybrid dataset, but the project intentionally does not turn those results into a claim of real-world production accuracy or declare a production model winner. The current deployment is a public portfolio demonstration of the implemented workflow—not a production customer-data processing system.

---

<div align="center">

**SUPPORTIQ / CUSTOMER SIGNAL INTELLIGENCE**  
*Evidence first. Policy explicit. Human review when needed.*

</div>
