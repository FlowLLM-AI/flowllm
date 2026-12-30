FROM python:3.12-slim-bookworm AS builder
WORKDIR /build
COPY pyproject.toml README.md LICENSE ./
COPY flowllm/ flowllm/
RUN --mount=type=cache,target=/root/.cache/pip \
    python -m venv /opt/venv \
    && /opt/venv/bin/pip install . \
    && /opt/venv/bin/pip check

FROM python:3.12-slim-bookworm
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
RUN useradd --create-home --home-dir /app --uid 1000 app \
    && install -d -o app -g app /app/.flowllm
COPY --from=builder /opt/venv /opt/venv
WORKDIR /app
USER app
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s \
    CMD ["flowllm", "health_check", "--url", "http://127.0.0.1:8080"]
CMD ["flowllm", "start", "service.host=0.0.0.0"]
