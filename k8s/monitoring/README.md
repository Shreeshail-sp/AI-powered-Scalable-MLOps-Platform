# Monitoring stack — Phase 2

Phase 2 deliverable: Prometheus + Grafana + Alertmanager wired up to the
ML service so we can answer questions like:
- _How many requests per second is the API handling?_
- _What's the p95 latency of `/predict`?_
- _Which pods are unhealthy right now?_
- _Did the last deploy increase error rate?_

The ML service already exposes Prometheus metrics on `/metrics` (mounted by
`prometheus-fastapi-instrumentator` in `app/main.py`). We just need a
Prometheus that scrapes them and a Grafana that visualises them.

## Architecture

```
┌─────────────────────┐
│  ml-service Pods    │
│  (exposes /metrics) │
└──────────┬──────────┘
           │ Prometheus scrapes every 15 s
           ▼
┌─────────────────────┐    ┌────────────────┐
│  Prometheus Server  │───▶│  Alertmanager  │──▶ Slack / Email
│  (TSDB)             │    └────────────────┘
└──────────┬──────────┘
           │ queries (PromQL)
           ▼
┌─────────────────────┐
│  Grafana            │
│  (dashboards)       │
└─────────────────────┘
```

## Setup (one-time)

We use the official `kube-prometheus-stack` Helm chart — it installs
Prometheus + Alertmanager + Grafana + a stack of pre-configured rules in
one go.

### 1. Install Helm

```bash
curl -fsSL https://get.helm.sh/helm-v3.14.0-linux-amd64.tar.gz | tar xz
sudo mv linux-amd64/helm /usr/local/bin/
```

### 2. Add the chart repo

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
```

### 3. Install the stack

```bash
helm install monitoring prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --create-namespace \
  --values k8s/monitoring/values.yaml
```

### 4. Apply our ServiceMonitor + alerts

```bash
kubectl apply -f k8s/monitoring/servicemonitor.yaml
kubectl apply -f k8s/monitoring/alerting-rules.yaml
```

### 5. Open Grafana

```bash
kubectl -n monitoring port-forward svc/monitoring-grafana 3000:80
# Open http://localhost:3000
# Default user: admin
# Default password: prom-operator (set in values.yaml — change this!)
```

### 6. Import the ML service dashboard

In Grafana → **Dashboards → Import** → paste the contents of
`grafana-dashboard.json` from this directory.

## What you get

### Out of the box (from kube-prometheus-stack)

- Cluster, node, and pod-level dashboards (CPU, memory, network).
- Kubernetes API server, scheduler, kubelet metrics.
- Default alerts for crash-looping pods, high CPU, low disk, etc.

### Custom for the ML service (this repo)

- **Dashboard** (`grafana-dashboard.json`): RPS, p50/p95/p99 latency, error
  rate, replica count, model version, in-flight requests.
- **ServiceMonitor** (`servicemonitor.yaml`): Tells Prometheus to scrape
  every pod with `app: ml-service` every 15 s.
- **Alerts** (`alerting-rules.yaml`):
  - `MLServiceDown` — 0 healthy pods for 2 min.
  - `MLServiceHighErrorRate` — >5% 5xx for 5 min.
  - `MLServiceHighLatency` — p95 > 500 ms for 5 min.
  - `MLServiceLowReplicas` — fewer than minReplicas pods running.

## Troubleshooting

- **No data in dashboards?** Check that `ServiceMonitor` is in the same
  namespace as the `Service` it targets (or the operator's CRDs allow
  cross-namespace selection — kube-prometheus-stack does by default).
- **Grafana shows but is empty?** Confirm Prometheus is scraping by visiting
  `kubectl -n monitoring port-forward svc/monitoring-kube-prometheus-prometheus 9090:9090`
  and querying `up{job="ml-service"}` — should return `1`.

## ELK (centralised logging)

For the logging half of Phase 2, we recommend **Elastic Cloud on Kubernetes (ECK)** or the
**Loki + Promtail** stack. Loki is lighter-weight and is the preferred default for this
project. See [`docs/phase-2-monitoring.md`](../../docs/phase-2-monitoring.md#loki) for the
install guide.
