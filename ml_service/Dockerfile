# =============================================================================
# Multi-stage Dockerfile for the MLOps Platform — ML service.
#
# Why multi-stage:
#   1. We compile sklearn / numpy wheels in a "builder" stage that has gcc.
#   2. We copy ONLY the runtime venv into a slim final image.
#   3. We train the model during build so the image is self-sufficient and
#      can serve predictions the moment a pod starts.
#
# Final image is ~250 MB and runs as a non-root user.
# =============================================================================

# ---------------------------------------------------------------------------- #
# Stage 1 — builder: install deps into a venv + train the model
# ---------------------------------------------------------------------------- #
FROM python:3.11-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

# System packages needed only at build time (gcc for native wheels).
RUN apt-get update \
 && apt-get install --no-install-recommends -y build-essential \
 && rm -rf /var/lib/apt/lists/*

# Install Python deps into an isolated venv that we'll copy to the final stage.
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt ./
RUN pip install --upgrade pip \
 && pip install -r requirements.txt

# Copy source and train the model so the artefact is baked into the image.
COPY app ./app
RUN python -m app.train


# ---------------------------------------------------------------------------- #
# Stage 2 — runtime: minimal Python image with only the venv + app + model
# ---------------------------------------------------------------------------- #
FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    PORT=8000 \
    LOG_LEVEL=INFO \
    MODEL_PATH=/app/models/iris.joblib \
    MODEL_VERSION=1.0.0

# Create an unprivileged user. Running as root inside containers is a
# common audit-finding in production, so we avoid it from day one.
RUN groupadd --system app && useradd --system --gid app --no-create-home app

WORKDIR /app

# Pull the venv and trained artefacts from the builder.
COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /build/app /app/app
COPY --from=builder /build/models /app/models

# Drop privileges.
RUN chown -R app:app /app
USER app

EXPOSE 8000

# Container-native healthcheck — k8s probes will hit /healthz too.
HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request,sys;\
sys.exit(0 if urllib.request.urlopen('http://localhost:8000/healthz').status==200 else 1)"

# Use uvicorn directly (single worker is fine — we scale horizontally with HPA).
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
