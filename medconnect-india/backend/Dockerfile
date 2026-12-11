# Multi-stage production Dockerfile for MedConnect India FastAPI Backend
# Stage 1: Build wheels & dependencies
FROM python:3.12-slim-bookworm AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --no-cache-dir --user -r requirements.txt

# Stage 2: Minimal unprivileged production runtime
FROM python:3.12-slim-bookworm AS runner

# Create non-root system group and user
RUN groupadd -g 10001 medconnect && \
    useradd -u 10001 -g medconnect -m -s /bin/bash medconnect

WORKDIR /app

# Install runtime PostgreSQL client library & curl for healthcheck
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy installed python wheels from builder
COPY --from=builder /root/.local /home/medconnect/.local
ENV PATH=/home/medconnect/.local/bin:$PATH
ENV PYTHONPATH=/app

# Copy application source code
COPY --chown=medconnect:medconnect . /app

# Make entrypoint executable
RUN chmod +x /app/entrypoint.sh && install -d -o medconnect -g medconnect -m 0700 /app/data/reports

USER medconnect

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -f http://127.0.0.1:8000/api/v1/health || exit 1

ENTRYPOINT ["/app/entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
