#!/usr/bin/env bash
# Spin up the full local stack (ML service + monitoring once Phase 2 is done).
# Equivalent to `make compose-up` but with extra checks.

set -euo pipefail

echo "==> Building images..."
docker compose build

echo "==> Starting stack..."
docker compose up -d

echo "==> Waiting for ml-service to be healthy..."
for i in {1..30}; do
  if curl -fsS http://localhost:8000/healthz >/dev/null 2>&1; then
    echo "    Ready."
    break
  fi
  echo "    Waiting... ($i/30)"
  sleep 2
done

echo ""
echo "==> Stack is up. Endpoints:"
echo "    API:           http://localhost:8000"
echo "    Swagger UI:    http://localhost:8000/docs"
echo "    Metrics:       http://localhost:8000/metrics"
echo "    Health:        http://localhost:8000/healthz"
echo ""
echo "==> Try a prediction:"
echo '    curl -X POST http://localhost:8000/predict \'
echo '      -H "Content-Type: application/json" \'
echo "      -d '{\"sepal_length\": 5.1, \"sepal_width\": 3.5, \"petal_length\": 1.4, \"petal_width\": 0.2}'"
echo ""
echo "==> Stop with: docker compose down"
