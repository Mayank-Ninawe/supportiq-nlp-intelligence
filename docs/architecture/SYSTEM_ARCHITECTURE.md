# SupportIQ - System Architecture

## Architecture Style

Single GitHub monorepository with independently
developed frontend, backend and ML components.

## Frontend

Next.js and TypeScript.

Responsibilities:
- User interface.
- Ticket input.
- Analysis results.
- 3D visualization.
- Model evaluation dashboard.

Hosting: Vercel.

## Backend

Python and FastAPI.

Responsibilities:
- API validation.
- Model loading.
- Prediction orchestration.
- Entity extraction.
- Business rules.
- Structured response generation.

Hosting: Render.

## Machine Learning

Approach A:
TF-IDF + Logistic Regression.

Approach B:
Fine-tuned DistilBERT.

Training:
Local environment or Google Colab.

Model artifacts:
Hugging Face Hub.

## Information Extraction

Business object extraction:
spaCy PhraseMatcher.

Structured slot extraction:
Regex and normalization.

## Business Intelligence

Intent refinement, category mapping
and rule-based priority assignment.

## Data Flow

Frontend -> FastAPI -> ML prediction ->
Information extraction -> Business rules ->
Structured JSON response -> Frontend.

## Important Constraints

Mock output must never be presented as actual
trained model output.

Large datasets and model checkpoints must not
be committed to Git.
