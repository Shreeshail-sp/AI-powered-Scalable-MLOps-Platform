"""Sanity checks for the meta endpoints."""

from __future__ import annotations


def test_root(client):
    r = client.get("/")
    assert r.status_code == 200
    body = r.json()
    assert body["service"] == "mlops-ml-service"
    assert "version" in body


def test_healthz_ok(client):
    r = client.get("/healthz")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["model_loaded"] is True


def test_metrics_endpoint(client):
    """Prometheus metrics endpoint should exist and return text/plain."""
    r = client.get("/metrics")
    assert r.status_code == 200
    assert "http_requests_total" in r.text or "process_" in r.text
