#!/usr/bin/env bash
# Convenience wrapper around `python -m app.train` — handles venv activation.

set -euo pipefail

cd "$(dirname "$0")/.."

if [ -d ".venv" ]; then
  # shellcheck disable=SC1091
  source .venv/bin/activate
fi

cd ml_service
python -m app.train

echo ""
echo "Model artifact:"
ls -lh models/iris.joblib
