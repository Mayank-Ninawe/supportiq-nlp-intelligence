FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1
ENV PIP_DISABLE_PIP_VERSION_CHECK=1
ENV SUPPORTIQ_RUNTIME_MODE=free_onnx
ENV PYTHONPATH=/app/backend
ENV PORT=8000

WORKDIR /app

COPY deployment/free/requirements.txt /app/deployment/free/requirements.txt

RUN python -m pip install --no-cache-dir -r /app/deployment/free/requirements.txt

COPY backend/app /app/backend/app
COPY deployment/free /app/deployment/free

RUN python /app/deployment/free/fetch_assets.py

EXPOSE 8000

CMD ["sh", "-c", "python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]