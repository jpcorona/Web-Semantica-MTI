# Backend FastAPI — Azure Container Apps (Linux / Python 3.12)
FROM python:3.12-slim
ARG APP_VERSION=local
ENV APP_VERSION=${APP_VERSION} \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    LLM_PROVIDER=mock \
    RETRIEVER=hybrid \
    PROMPT_VERSION=v1 \
    LOG_TO_STDOUT=1 \
    TRACES_PATH=/tmp/agenticops/traces.jsonl \
    TICKETS_PATH=/tmp/agenticops/tickets.jsonl \
    DD_SERVICE=agenticops-api \
    DD_TRACE_AGENT_URL=http://127.0.0.1:8126 \
    DD_TRACE_ENABLED=true \
    DD_LOGS_INJECTION=true \
    PORT=8080
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY app ./app
RUN useradd --create-home --uid 10001 appuser
USER appuser
EXPOSE 8080
CMD ["sh", "-c", "exec ddtrace-run uvicorn app.api:app --host 0.0.0.0 --port ${PORT}"]
