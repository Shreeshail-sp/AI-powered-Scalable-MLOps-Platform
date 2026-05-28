"""
FastAPI application — the ML service entry point.

Exposes:
    GET  /            -> service metadata
    GET  /healthz     -> liveness/readiness probe (used by k8s)
    GET  /metrics     -> Prometheus metrics
    POST /predict     -> run the model on one Iris sample
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, status
from prometheus_fastapi_instrumentator import Instrumentator

from app.config import settings
from app.model import Model, ModelNotLoadedError
from app.schemas import HealthResponse, PredictRequest, PredictResponse

logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# Singleton model. Loaded once during the FastAPI lifespan.
model = Model(artifact_path=settings.model_path)


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Startup: load the model. Shutdown: log only — nothing to free for joblib."""
    logger.info("Starting %s v%s", settings.app_name, settings.app_version)
    try:
        model.load()
    except ModelNotLoadedError as exc:
        # Don't crash the pod — let /healthz report 'not ready' so k8s
        # can keep the old pod serving traffic during rollouts.
        logger.error("Model failed to load: %s", exc)
    yield
    logger.info("Shutting down")


app = FastAPI(
    title="MLOps Platform — ML Service",
    description=(
        "FastAPI service exposing a trained classifier. "
        "Part of the AI-powered Scalable MLOps Platform."
    ),
    version=settings.app_version,
    lifespan=lifespan,
)

# Prometheus instrumentation — /metrics endpoint is auto-mounted.
Instrumentator().instrument(app).expose(app, endpoint="/metrics")


# --------------------------------------------------------------------------- #
# Routes
# --------------------------------------------------------------------------- #


@app.get("/", tags=["meta"])
def root() -> dict[str, str]:
    """Service identity."""
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "model_version": settings.model_version,
        "docs": "/docs",
        "health": "/healthz",
        "metrics": "/metrics",
    }


@app.get("/healthz", response_model=HealthResponse, tags=["meta"])
def healthz() -> HealthResponse:
    """Kubernetes liveness + readiness probe."""
    return HealthResponse(
        status="ok" if model.is_loaded else "model-not-loaded",
        model_loaded=model.is_loaded,
        model_version=settings.model_version,
        app_version=settings.app_version,
    )


@app.post("/predict", response_model=PredictResponse, tags=["inference"])
def predict(payload: PredictRequest) -> PredictResponse:
    """Run the model on a single Iris sample."""
    if not model.is_loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model is not loaded. Train it and restart the service.",
        )

    try:
        class_id, class_name, probabilities = model.predict(payload.model_dump())
    except ModelNotLoadedError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc
    except Exception as exc:
        logger.exception("Prediction failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Prediction failed: {exc}",
        ) from exc

    return PredictResponse(
        prediction=class_name,
        class_id=class_id,
        probabilities=probabilities,
        model_version=settings.model_version,
    )
