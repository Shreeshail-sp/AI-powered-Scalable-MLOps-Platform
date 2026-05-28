"""Direct unit tests on the Model class — no HTTP layer."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.model import CLASS_NAMES, Model, ModelNotLoadedError


def test_loads_from_path(trained_model_path: Path):
    m = Model(artifact_path=trained_model_path)
    assert not m.is_loaded
    m.load()
    assert m.is_loaded


def test_predict_returns_valid_class(trained_model_path: Path):
    m = Model(artifact_path=trained_model_path)
    m.load()
    class_id, name, proba = m.predict(
        {"sepal_length": 5.1, "sepal_width": 3.5, "petal_length": 1.4, "petal_width": 0.2}
    )
    assert 0 <= class_id <= 2
    assert name in CLASS_NAMES
    assert set(proba.keys()) == set(CLASS_NAMES)


def test_predict_raises_when_not_loaded(trained_model_path: Path):
    m = Model(artifact_path=trained_model_path)
    with pytest.raises(ModelNotLoadedError):
        m.predict(
            {"sepal_length": 5.1, "sepal_width": 3.5, "petal_length": 1.4, "petal_width": 0.2}
        )


def test_load_missing_artifact(tmp_path: Path):
    m = Model(artifact_path=tmp_path / "does-not-exist.joblib")
    with pytest.raises(ModelNotLoadedError):
        m.load()
