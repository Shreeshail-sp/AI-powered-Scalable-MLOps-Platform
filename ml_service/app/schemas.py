"""
Pydantic request / response schemas.

These are public contracts — bumping them is a breaking change for callers,
so think twice before editing.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class PredictRequest(BaseModel):
    """One Iris flower's measurements, in centimetres."""

    sepal_length: float = Field(..., ge=0, le=20, examples=[5.1])
    sepal_width: float = Field(..., ge=0, le=20, examples=[3.5])
    petal_length: float = Field(..., ge=0, le=20, examples=[1.4])
    petal_width: float = Field(..., ge=0, le=20, examples=[0.2])


class PredictResponse(BaseModel):
    """The model's prediction plus its calibrated confidence per class."""

    prediction: str = Field(..., description="Predicted species name.")
    class_id: int = Field(..., ge=0, description="Predicted class id (0-2).")
    probabilities: dict[str, float] = Field(
        ..., description="Per-class probability, summing to ~1.0."
    )
    model_version: str = Field(..., description="Version of the loaded model.")


class HealthResponse(BaseModel):
    """Liveness / readiness probe response."""

    status: str
    model_loaded: bool
    model_version: str
    app_version: str
