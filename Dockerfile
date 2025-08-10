# syntax=docker/dockerfile:1.7
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN useradd -ms /bin/bash appuser
WORKDIR /app

COPY pyproject.toml README.md ./
RUN pip install -U pip && pip install -e .[dev]

COPY . .
RUN chown -R appuser:appuser /app
USER appuser

CMD ["pytest", "-q"]