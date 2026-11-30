FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app:/app/src
ENV APP_HOST=0.0.0.0
ENV APP_PORT=8000

COPY requirements.txt /app/requirements.txt
RUN pip install --default-timeout=120 --retries 10 --no-cache-dir -r /app/requirements.txt

COPY pyproject.toml README.md hira_agent_schema.yaml .env.example /app/
COPY src /app/src
COPY ingest /app/ingest
COPY high_level_retrieval /app/high_level_retrieval
COPY graph_app /app/graph_app
COPY ["dataset/The 36 HIRAs", "/app/dataset/The 36 HIRAs"]
COPY ["dataset/The 36 HIRAs", "/app/The 36 HIRAs"]

EXPOSE 8000

CMD ["sh", "-c", "python -m uvicorn voice_intelligence.main:app --app-dir src --host 0.0.0.0 --port ${PORT:-8000}"]
