# Erasyntech ERP — Render (Docker) web service: BFF + in-process Tryton 8.0.15.
# Build context is the repository root; all packages are installed from
# paths inside the repo. No secrets are baked into the image; configuration
# comes from environment variables at runtime (see hosted_app.py).
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    TZ=UTC

WORKDIR /app

# Local packages first (platform/control + tryton integration satisfy the
# BFF's erasyntech-control / erasyntech-tryton-integration requirements).
COPY platform ./platform
COPY tryton_integration ./tryton_integration
COPY tryton-modules/inqilab_asset ./tryton-modules/inqilab_asset
COPY bff ./bff

RUN pip install --upgrade pip \
    && pip install ./platform ./tryton_integration ./tryton-modules/inqilab_asset \
    && pip install "./bff[server]" \
    && useradd --create-home --uid 10001 appuser \
    && mkdir -p /tmp/erasyntech-tryton-data \
    && chown -R appuser:appuser /tmp/erasyntech-tryton-data

USER appuser

EXPOSE 10000

# Render injects $PORT (default 10000 locally). Health: GET /api/v1/health.
CMD ["/bin/sh", "-c", "exec uvicorn erasyntech_bff.hosted_app:create_hosted_bff_app --factory --host 0.0.0.0 --port ${PORT:-10000}"]
