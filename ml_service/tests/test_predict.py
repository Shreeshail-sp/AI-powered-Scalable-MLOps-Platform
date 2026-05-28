"""End-to-end tests for the /predict endpoint."""

from __future__ import annotations

import pytest

# These three samples are taken straight from the Iris dataset, one per class.
# If the model is ever this badly broken, fail loudly.
KNOWN_SAMPLES = [
    # (features, expected species)
    ({"sepal_length": 5.1, "sepal_width": 3.5, "petal_length": 1.4, "petal_width": 0.2}, "setosa"),
    (
        {"sepal_length": 6.0, "sepal_width": 2.9, "petal_length": 4.5, "petal_width": 1.5},
        "versicolor",
    ),
    (
        {"sepal_length": 7.3, "sepal_width": 2.9, "petal_length": 6.3, "petal_width": 1.8},
        "virginica",
    ),
]


@pytest.mark.parametrize("payload,expected", KNOWN_SAMPLES)
def test_predict_known_samples(client, payload, expected):
    r = client.post("/predict", json=payload)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["prediction"] == expected
    assert 0 <= body["class_id"] <= 2
    assert set(body["probabilities"].keys()) == {"setosa", "versicolor", "virginica"}
    # Probabilities must sum to ~1.
    assert abs(sum(body["probabilities"].values()) - 1.0) < 1e-3


def test_predict_validation_error(client):
    """Negative numbers should be rejected by Pydantic."""
    r = client.post(
        "/predict",
        json={
            "sepal_length": -1,
            "sepal_width": 3.5,
            "petal_length": 1.4,
            "petal_width": 0.2,
        },
    )
    assert r.status_code == 422


def test_predict_missing_field(client):
    r = client.post("/predict", json={"sepal_length": 5.1})
    assert r.status_code == 422


def test_predict_response_includes_model_version(client):
    r = client.post(
        "/predict",
        json=KNOWN_SAMPLES[0][0],
    )
    assert r.status_code == 200
    assert "model_version" in r.json()
