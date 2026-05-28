"""
Model loading + prediction.

The whole rest of the codebase only ever imports `Model` — so swapping
the underlying ML library (sklearn -> PyTorch, etc.) only touches THIS file.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import ClassVar

import joblib
import numpy as np

logger = logging.getLogger(__name__)

# Iris dataset class names, in the order the model returns them.
CLASS_NAMES: list[str] = ["setosa", "versicolor", "virginica"]


class ModelNotLoadedError(RuntimeError):
    """Raised when /predict is hit but the model artifact never loaded."""


class Model:
    """Thin wrapper around the trained sklearn classifier."""

    # Order MUST match the training feature order.
    FEATURE_ORDER: ClassVar[tuple[str, ...]] = (
        "sepal_length",
        "sepal_width",
        "petal_length",
        "petal_width",
    )

    def __init__(self, artifact_path: Path) -> None:
        self.artifact_path = artifact_path
        self._estimator = None

    # --- Lifecycle --------------------------------------------------------- #

    def load(self) -> None:
        """Deserialize the joblib artefact into memory."""
        if not self.artifact_path.exists():
            raise ModelNotLoadedError(
                f"Model artifact not found at {self.artifact_path}. "
                "Train it with `make train` (or `python -m app.train`) first."
            )
        logger.info("Loading model from %s", self.artifact_path)
        self._estimator = joblib.load(self.artifact_path)
        logger.info("Model loaded successfully")

    @property
    def is_loaded(self) -> bool:
        return self._estimator is not None

    # --- Inference --------------------------------------------------------- #

    def predict(self, features: dict[str, float]) -> tuple[int, str, dict[str, float]]:
        """
        Predict the species and per-class probabilities for one Iris sample.

        Returns:
            (class_id, class_name, {class_name: probability})
        """
        if self._estimator is None:
            raise ModelNotLoadedError("Model is not loaded.")

        x = np.array([[features[f] for f in self.FEATURE_ORDER]], dtype=np.float64)

        class_id = int(self._estimator.predict(x)[0])
        class_name = CLASS_NAMES[class_id]

        proba = self._estimator.predict_proba(x)[0]
        probabilities = {
            name: round(float(p), 4) for name, p in zip(CLASS_NAMES, proba, strict=False)
        }

        return class_id, class_name, probabilities
