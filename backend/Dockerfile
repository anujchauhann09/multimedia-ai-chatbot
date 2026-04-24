FROM python:3.11-slim AS base

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /backend
ENV PYTHONPATH=/

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# test stage 
FROM base AS test
COPY requirements-test.txt .
RUN pip install --no-cache-dir -r requirements-test.txt
CMD ["pytest", "tests/", "-v"]

# production stage 
FROM base AS production
RUN adduser --disabled-password --gecos "" appuser \
    && mkdir -p /backend/uploads \
    && chown -R appuser /backend
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1
CMD ["sh", "-c", "alembic upgrade head && uvicorn backend.app.main:app --host 0.0.0.0 --port 8000"]
