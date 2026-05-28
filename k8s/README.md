# Kubernetes manifests

Kustomize-based manifests that deploy the ML service to any k8s cluster
(EKS, minikube, kind, k3s — they all work).

## Layout

```
k8s/
├── base/                    # Common manifests + sane defaults
│   ├── namespace.yaml
│   ├── configmap.yaml
│   ├── deployment.yaml
│   ├── service.yaml
│   ├── hpa.yaml             # Horizontal Pod Autoscaler (CPU-based)
│   ├── ingress.yaml         # Optional — comment out if you don't have an ingress controller
│   └── kustomization.yaml
│
├── overlays/                # Per-environment patches
│   ├── dev/                 # 1 replica, debug logging
│   ├── staging/             # 2 replicas
│   └── prod/                # HPA 2-10 replicas, prod logging
│
└── monitoring/              # Phase 2 — Prometheus + Grafana
    └── README.md
```

## Quick deploy

```bash
# Apply the base manifests
kubectl apply -k k8s/base

# Or apply a specific overlay
kubectl apply -k k8s/overlays/dev
kubectl apply -k k8s/overlays/prod

# Watch the rollout
kubectl get pods,svc,hpa -n mlops -w

# Hit the API via port-forward
kubectl port-forward -n mlops svc/ml-service 8080:80
curl http://localhost:8080/healthz
```

## Image reference

The base manifests reference `IMAGE_PLACEHOLDER`. The overlays patch in the
real image:

- `dev` -> `ghcr.io/shreeshail-sp/mlops-platform-ml-service:dev`
- `staging` -> `ghcr.io/shreeshail-sp/mlops-platform-ml-service:staging`
- `prod` -> `<account>.dkr.ecr.<region>.amazonaws.com/mlops-platform-ml-service:<sha>`

The CI/CD pipeline (`.github/workflows/deploy.yml`) updates the image tag
automatically on each successful build.

## Probes

The deployment uses three probes:

| Probe         | Endpoint   | What it does |
| ------------- | ---------- | ------------ |
| `startupProbe` | `/healthz` | Gives the model up to 30 s to load before liveness checks start. |
| `livenessProbe` | `/healthz` | Restarts the pod if the API hangs. |
| `readinessProbe` | `/healthz` | Removes the pod from the Service when the model isn't loaded. |

## Auto-scaling

`hpa.yaml` configures CPU-based autoscaling:

- Min replicas: 2
- Max replicas: 10
- Target CPU: 70%

When traffic spikes and pods exceed 70% CPU, HPA spawns more pods
(up to 10). When traffic drops, it scales down — but not below 2,
so you always have redundancy.

For Phase 2 you can extend this to scale on custom Prometheus metrics
(e.g. `http_requests_per_second`) using KEDA or Prometheus Adapter.
