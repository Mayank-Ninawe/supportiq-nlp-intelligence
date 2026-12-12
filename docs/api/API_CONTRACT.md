# SupportIQ API Contract

## Base URL

Local development:
http://localhost:8000

## Primary Analysis Endpoint

POST /api/v1/analyze

## Request Fields

text:
Customer-support message.

model:
tfidf | distilbert | both

decision_model:
tfidf | distilbert

## Model Output

Each selected classifier returns:
- Predicted base intent.
- Confidence score.
- Top predictions.
- Model version.

## Business Analysis Output

- Base intent.
- Refined intent when supported by evidence.
- Problem category.
- Priority.
- Extracted entities.
- Secondary signals.
- Review indicator.

## Other Endpoints

GET /health/live
GET /health/ready
GET /api/v1/taxonomy
GET /api/v1/examples
GET /api/v1/model-info
GET /api/v1/metrics

Full schemas will be implemented and validated
during API development.

No model predictions are claimed at this stage.
