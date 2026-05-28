#!/usr/bin/env bash
# ============================================================================
# Quick load test using k6 (https://k6.io/).
#
# Sends a sustained burst of /predict requests to the ML service and prints
# RPS, p95 latency, error rate. Use this in Phase 2 to verify HPA actually
# scales pods up under load.
#
# Usage:
#   bash scripts/load_test.sh [URL] [DURATION] [VUS]
#
#   URL       Default: http://localhost:8000
#   DURATION  Default: 60s
#   VUS       Virtual users (concurrency). Default: 50
#
# Requires k6:
#   curl -sL https://github.com/grafana/k6/releases/latest/download/k6-v0.50.0-linux-amd64.tar.gz | tar xz
# ============================================================================

set -euo pipefail

URL="${1:-http://localhost:8000}"
DURATION="${2:-60s}"
VUS="${3:-50}"

if ! command -v k6 >/dev/null 2>&1; then
  echo "Error: k6 is not installed."
  echo "Install: https://k6.io/docs/get-started/installation/"
  exit 1
fi

echo "=========================================="
echo "Load test against: $URL"
echo "Duration:         $DURATION"
echo "Virtual users:    $VUS"
echo "=========================================="
echo ""

cat > /tmp/load_test.js <<'EOF'
import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  vus: __ENV.VUS ? parseInt(__ENV.VUS) : 50,
  duration: __ENV.DURATION || '60s',
  thresholds: {
    http_req_failed: ['rate<0.01'],     // <1% errors
    http_req_duration: ['p(95)<500'],   // p95 latency < 500 ms
  },
};

const SAMPLES = [
  { sepal_length: 5.1, sepal_width: 3.5, petal_length: 1.4, petal_width: 0.2 },
  { sepal_length: 6.0, sepal_width: 2.9, petal_length: 4.5, petal_width: 1.5 },
  { sepal_length: 7.3, sepal_width: 2.9, petal_length: 6.3, petal_width: 1.8 },
];

export default function () {
  const url = __ENV.URL || 'http://localhost:8000';
  const payload = SAMPLES[Math.floor(Math.random() * SAMPLES.length)];
  const res = http.post(`${url}/predict`, JSON.stringify(payload), {
    headers: { 'Content-Type': 'application/json' },
  });
  check(res, {
    'status is 200': (r) => r.status === 200,
    'has prediction':  (r) => r.json('prediction') !== undefined,
  });
  sleep(0.05);
}
EOF

URL="$URL" DURATION="$DURATION" VUS="$VUS" k6 run /tmp/load_test.js
