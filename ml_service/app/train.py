"""
Train the demo Iris classifier and serialise it to disk.

In a real-world MLOps platform this would be the entry-point of an
offline training pipeline (Airflow / Kubeflow / GitHub Actions matrix).
For this reference platform, training is intentionally simple:
sklearn's built-in Iris dataset, a Logistic Regression, save with joblib.

Run:
    cd ml_service
    python -m app.train
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import joblib
from sklearn.datasets import load_iris
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("train")


def train() -> Pipeline:
    """Train a small Iris classifier and return the fitted pipeline."""
    logger.info("Loading Iris dataset")
    data = load_iris()
    x, y = data.data, data.target

    logger.info("Splitting 80/20 train/test (stratified)")
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.2, random_state=42, stratify=y
    )

    pipeline = Pipeline(
        steps=[
            ("scaler", StandardScaler()),
            ("clf", LogisticRegression(max_iter=500, random_state=42)),
        ]
    )

    logger.info("Fitting model")
    pipeline.fit(x_train, y_train)

    preds = pipeline.predict(x_test)
    accuracy = accuracy_score(y_test, preds)
    logger.info("Test accuracy: %.4f", accuracy)
    logger.info("\n%s", classification_report(y_test, preds, target_names=data.target_names))

    return pipeline


def save(pipeline: Pipeline, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, path)
    logger.info("Saved model to %s (%.1f KB)", path, path.stat().st_size / 1024)


def main() -> int:
    pipeline = train()
    save(pipeline, settings.model_path)
    logger.info("Done. Model version: %s", settings.model_version)
    return 0


if __name__ == "__main__":
    sys.exit(main())
