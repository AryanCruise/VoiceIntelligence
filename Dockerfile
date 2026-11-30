FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app/src
ENV APP_HOST=0.0.0.0
ENV APP_PORT=8000

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY pyproject.toml README.md hira_agent_schema.yaml plant-voice-intelligence-spec.md .env.example /app/
COPY src /app/src
COPY ["The 36 HIRAs", "/app/The 36 HIRAs"]

RUN python -m voice_intelligence.ingest

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "voice_intelligence.main:app", "--app-dir", "src", "--host", "0.0.0.0", "--port", "8000"]
