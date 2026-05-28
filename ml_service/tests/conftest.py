"""
Shared pytest fixtures.

We train a fresh Iris model into a tempdir so the test suite never depends
on a pre-existing artefact on disk. This makes `pytest` reproducible in CI
without a separate "train first" step.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="session")
def trained_model_path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Train a model into a temp dir and return its path."""
    from app.train import save, train

    out_dir = tmp_path_factory.mktemp("models")
    artifact = out_dir / "iris.joblib"
    save(train(), artifact)
    return artifact


@pytest.fixture(scope="session")
def client(trained_model_path: Path) -> TestClient:
    """FastAPI TestClient with a freshly-trained model loaded."""
    # The app reads MODEL_PATH from env at import time via Settings, so set it
    # BEFORE importing app.main.
    os.environ["MODEL_PATH"] = str(trained_model_path)

    # Force a fresh import so it picks up the new env.
    import importlib

    import app.config
    import app.main

    importlib.reload(app.config)
    importlib.reload(app.main)

    with TestClient(app.main.app) as client:
        yield client
