# Architecture

This document is the canonical view of how every piece of the MLOps platform fits together.

## High-level data flow

```
        ┌──────────────────────────────────────────────────────────────────┐
        │                          DEVELOPER                               │
        │     git push → opens PR → merges to main → tags v1.x.x           │
        └────────────────────────────┬─────────────────────────────────────┘
                                     │
                                     ▼
        ┌──────────────────────────────────────────────────────────────────┐
        │                       GITHUB ACTIONS                             │
        │                                                                  │
        │  ci.yml ──▶ lint, test (matrix Py 3.11+3.12), build, smoke-test  │
        │      │                                                           │
        │      ▼                                                           │
        │  docker-publish.yml ──▶ build image, push to GHCR/ECR            │
        │      │                                                           │
        │      ▼                                                           │
        │  deploy.yml ──▶ kubectl apply (kustomize overlay), rollout       │
        │                  status, smoke-test, auto-rollback on failure   │
        └────────────────────────────┬─────────────────────────────────────┘
                                     │
                ┌────────────────────┴─────────────────────┐
                ▼                                          ▼
   ┌──────────────────────────┐          ┌──────────────────────────────┐
   │   AMAZON ECR / GHCR      │          │   TERRAFORM-PROVISIONED      │
   │   container images       │          │   AWS INFRASTRUCTURE         │
   │   (versioned, scanned)   │          │                              │
   └──────────┬───────────────┘          │   • VPC + 4 subnets          │
              │                          │   • ECR (encrypted)          │
              │ pulled by                │   • EKS cluster              │
              ▼                          │   • IAM roles                │
   ┌──────────────────────────┐          └──────────────────────────────┘
   │   KUBERNETES (EKS)       │
   │                          │
   │   ┌────────────────────┐ │     ┌──────────────────────────────────┐
   │   │ Deployment         │ │     │  PROMETHEUS                      │
   │   │  • RollingUpdate   │◄┼─────│  scrapes /metrics every 15 s     │
   │   │  • startup +       │ │     │  + alerting rules                │
   │   │    liveness +      │ │     └────────────────┬─────────────────┘
   │   │    readiness probe │ │                      │
   │   │  • non-root user   │ │                      ▼
   │   │  • read-only fs    │ │     ┌──────────────────────────────────┐
   │   └────────────────────┘ │     │  GRAFANA                         │
   │   ┌────────────────────┐ │     │  custom dashboards: RPS, p95,    │
   │   │ HPA (CPU+memory)   │ │     │  error rate, replicas, memory    │
   │   │ 2-10 replicas      │ │     └──────────────────────────────────┘
   │   └────────────────────┘ │
   │   ┌────────────────────┐ │     ┌──────────────────────────────────┐
   │   │ Service (ClusterIP)│ │     │  ALERTMANAGER                    │
   │   └────────────────────┘ │     │  routes alerts to Slack / email  │
   │   ┌────────────────────┐ │     └──────────────────────────────────┘
   │   │ Ingress (nginx/ALB)│ │
   │   │ TLS-terminated     │ │     ┌──────────────────────────────────┐
   │   └────────┬───────────┘ │     │  LOKI                            │
   │            │             │     │  centralised pod logs            │
   └────────────┼─────────────┘     └──────────────────────────────────┘
                │
                ▼
        ┌──────────────────┐
        │     END USER     │
        │   POST /predict  │
        └──────────────────┘
```

## Component inventory

| Component | Where it lives | Why it exists |
| --------- | -------------- | ------------- |
| **FastAPI ML service** | `ml_service/app/` | Serves predictions over HTTP. |
| **Iris classifier** | `ml_service/app/model.py` + `train.py` | Demo model. Replace with any sklearn / PyTorch model — only `model.py` needs to change. |
| **Multi-stage Dockerfile** | `ml_service/Dockerfile` | Produces a ~250 MB non-root image with the model baked in. |
| **Kubernetes manifests** | `k8s/base/` + `k8s/overlays/` | Deployment, Service, HPA, Ingress. Kustomize overlays for dev/staging/prod. |
| **Terraform IaC** | `infra/` | VPC, ECR, EKS — all reproducible, all destroyable in one command. |
| **CI workflow** | `.github/workflows/ci.yml` | Lint, test (matrix), Docker build, kustomize + terraform validate. |
| **Publish workflow** | `.github/workflows/docker-publish.yml` | Builds + tags + pushes images on every merge to main and on tags. |
| **Deploy workflow** | `.github/workflows/deploy.yml` | `kubectl apply`, waits for rollout, smoke-tests, auto-rolls-back on failure. |
| **Monitoring stack** | `k8s/monitoring/` | Helm values + ServiceMonitor + alert rules + Grafana dashboard. |
| **Phase docs** | `docs/phase-*.md` | Step-by-step guide for each monthly deliverable. |

## Request lifecycle

When a user POSTs to `/predict`:

1. Request enters the cluster via the **Ingress** (nginx or ALB).
2. Ingress routes to the **Service** (ClusterIP).
3. Service load-balances across healthy **Pods** (selected via readiness probe).
4. Pod's **FastAPI** parses the JSON, validates with **Pydantic**, hits **`Model.predict`**.
5. `Model.predict` runs the cached sklearn pipeline (no disk I/O on the hot path).
6. Response is JSON-serialized and returned.
7. **`prometheus-fastapi-instrumentator`** records the request duration + status code.
8. **Prometheus** scrapes the metric within 15 s.
9. **Grafana** renders it on the dashboard within ~30 s.
10. If error rate or latency breaks an alert rule, **Alertmanager** fires.

End-to-end p99 latency on a t3.small node: typically **< 30 ms**.

## Deploy lifecycle (rolling update)

When `kubectl apply` runs against a new image:

1. Deployment controller creates a new ReplicaSet with `maxSurge: 1, maxUnavailable: 0`.
2. New pod starts. Its **startupProbe** has up to 30 s to mark it ready.
3. Once ready, traffic starts flowing to the new pod via the Service.
4. One old pod is terminated. SIGTERM → `terminationGracePeriodSeconds: 30` → SIGKILL.
5. Repeat until all pods are on the new image.
6. **Rollback**: `kubectl rollout undo` reverts in seconds. Triggered automatically by
   `deploy.yml` if the smoke test fails.

## Failure modes (and how the platform recovers)

| Failure | Detector | Recovery |
| ------- | -------- | -------- |
| Pod crashes | `livenessProbe` fails 3× | k8s restarts the pod |
| Model fails to load | `readinessProbe` returns 503 | Pod removed from Service; old pod keeps serving |
| Traffic spike | HPA sees CPU > 70% | Scales up, max 10 pods |
| Bad deploy | `deploy.yml` smoke test fails | `kubectl rollout undo` runs automatically |
| Node dies | `topologySpreadConstraints` already had pods on other nodes | No traffic loss |
| AZ outage | 2 AZs in Terraform networking | Other AZ keeps serving |
