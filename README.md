# SupportIQ

## Transformer-Based Customer Support Intelligence Platform

SupportIQ is an NLP application designed to analyze
unstructured customer-support messages and extract
meaningful business information.

## Project Objectives

- Customer-support intent classification.
- TF-IDF + Logistic Regression baseline.
- Fine-tuned DistilBERT classifier.
- Business entity and structured information extraction.
- Explainable priority assignment.
- Model performance comparison.
- REST API and user-facing web application.

## Technology Stack

### Frontend
- Next.js
- TypeScript
- Tailwind CSS
- Three.js
- React Three Fiber
- Motion

### Backend
- Python
- FastAPI
- Pydantic

### Machine Learning
- Scikit-learn
- PyTorch
- Hugging Face Transformers
- ONNX Runtime

### Deployment
- Vercel
- Render
- Hugging Face Hub

## Repository Structure

- frontend/: Next.js application
- backend/: FastAPI application
- ml/: ML training and evaluation
- configs/: Project configurations
- contracts/: API contracts
- docs/: Technical documentation
- assets/: Project visual assets
- deployment/: Deployment configurations

## Development Status

Current completed milestone: Phase 14 - Full-stack Integration & Testing. Next: Phase 15 - Production Deployment & Finalization.

The SupportIQ Workbench is being connected to the versioned FastAPI service. Machine-learning models are not yet trained or registered. Valid analysis requests therefore receive an explicit unavailable response; the application does not fabricate predictions or evaluation metrics.

## Local Development

Frontend:

    cd frontend
    pnpm dev

Backend:

    cd backend
    python -m uvicorn app.main:app --reload

## Project Principles

- Reproducible experiments.
- Honest model evaluation.
- Modular architecture.
- Explainable business rules.
- Privacy-conscious handling of ticket text.
