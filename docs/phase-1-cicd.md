# Phase 1 — Infrastructure Setup & CI/CD Pipeline Foundation

**Status:** ✅ Complete
**Month:** 1
**Submission deliverables:** see [Submission checklist](#submission-checklist)

---

## Goal

Build the cloud infrastructure (VPC + ECR + EKS) and set up automated CI/CD
workflows that take a `git push` → tested + linted → Docker image →
deployed to Kubernetes. **Zero manual steps from commit to running pod.**

## What was built

### 1. Cloud infrastructure (Terraform)

[`infra/`](../infra/)

- **VPC** with a `10.0.0.0/16` block.
- **2 public + 2 private subnets** across `us-east-1a` and `us-east-1b` for HA.
- **Internet Gateway** for public subnets, **NAT Gateway** for private egress.
- **ECR repository** with image scanning + lifecycle policy (keeps 10 most recent).
- **EKS cluster** with a managed node group on `t3.small` (opt-in via `enable_eks=true`).
- **IAM roles** for the cluster control plane, worker nodes, and ECR pulls.
- All resources are tagged consistently and tear-downable in one command.

### 2. Containerized ML application

[`ml_service/`](../ml_service/)

- **FastAPI** API with three endpoints: `/`, `/healthz`, `/predict`.
- **Iris classifier** (sklearn LogisticRegression in a Pipeline with StandardScaler).
- **Pydantic v2** request/response schemas with field validation.
- **prometheus-fastapi-instrumentator** auto-mounts a `/metrics` endpoint
  (used in Phase 2).
- **Multi-stage Dockerfile**:
  - Builder stage installs deps and trains the model into the image.
  - Runtime stage is a slim non-root image (`uid=1000`, no shell access needed).
  - Total size: ~250 MB.

### 3. CI/CD pipelines

[`.github/workflows/`](../.github/workflows/)

| Workflow | Triggers | Does |
| -------- | -------- | ---- |
| `ci.yml` | Every push + PR | ruff lint + format check, pytest matrix on Py 3.11/3.12, Docker build with cache, real `/predict` smoke test, `kubectl kustomize` validation, `terraform validate`. |
| `docker-publish.yml` | Push to `main`, version tags | Builds + multi-tag pushes the image to GitHub Container Registry. ECR login is wired in (commented). |
| `deploy.yml` | Version tags or manual dispatch | `kubectl apply` of the right kustomize overlay, waits for rollout, port-forwards + curls `/healthz`, automatically rolls back on failure. |

### 4. Kubernetes deployment

[`k8s/`](../k8s/)

- **Deployment** with rolling updates (`maxSurge: 1, maxUnavailable: 0`),
  startup + liveness + readiness probes, non-root user, read-only root
  filesystem, dropped capabilities, topology spread constraints.
- **Service** (ClusterIP) on port 80 → 8000.
- **HPA** (`autoscaling/v2`) with CPU + memory targets and tuned scale-up/down
  behavior.
- **Ingress** with TLS support (nginx-ingress by default).
- **ConfigMap** for app-level env (LOG_LEVEL, MODEL_VERSION).
- **Kustomize overlays** for `dev`, `staging`, and `prod`.

### 5. Local development

- `make install` → venv + deps in one command.
- `make train` → trains model + writes artifact.
- `make run` → FastAPI on `http://localhost:8000`.
- `make test` → pytest with 91% coverage.
- `make docker-build && make docker-run` → exact image that gets shipped.
- `docker-compose.yml` → full local stack (Phase 2 will add Prometheus/Grafana here).

## How to run the deliverable

End-to-end demo on your laptop, no cloud account needed:

```bash
git clone https://github.com/Shreeshail-sp/AI-powered-Scalable-MLOps-Platform.git
cd AI-powered-Scalable-MLOps-Platform
make install
make train
make test           # 13 tests pass with 91% coverage
make docker-build
make docker-run     # Open http://localhost:8000/docs

# In another terminal:
curl -X POST http://localhost:8000/predict \
  -H 'Content-Type: application/json' \
  -d '{"sepal_length": 5.1, "sepal_width": 3.5, "petal_length": 1.4, "petal_width": 0.2}'
```

## How to deploy to the cloud (when AWS credentials are ready)

```bash
# 1. Provision infra (~5 min)
cp infra/terraform.tfvars.example infra/terraform.tfvars
# Edit terraform.tfvars: set enable_eks = true
make terraform-init
make terraform-apply

# 2. Point kubectl at the new cluster
$(terraform -chdir=infra output -raw kubeconfig_command)

# 3. CI publishes the first image when you push a tag
git tag v1.0.0
git push origin v1.0.0
# -> docker-publish.yml runs, image lands in GHCR (or ECR if you switch)
# -> deploy.yml runs, applies dev overlay, waits for rollout, smoke-tests

# 4. Verify
kubectl get pods,svc,hpa -n mlops-dev
kubectl port-forward -n mlops-dev svc/dev-ml-service 8080:80
curl http://localhost:8080/healthz
```

## Submission checklist

| Required deliverable                          | Where it lives                                    | Status |
| --------------------------------------------- | ------------------------------------------------- | :----: |
| GitHub repository with CI/CD configurations   | `.github/workflows/{ci,docker-publish,deploy}.yml` | ✅ |
| Terraform infrastructure scripts              | `infra/*.tf`                                      | ✅ |
| Dockerized ML application                     | `ml_service/Dockerfile`                           | ✅ |
| Working CI/CD deployment demo                 | `make docker-run` + `deploy.yml`                  | ✅ |
| Infrastructure architecture documentation     | [`docs/architecture.md`](architecture.md)         | ✅ |

## Demo script (for the project review)

1. **Show the repo structure** (3 lines: `tree -L 2`).
2. **Run `make test`** — all green, 91% coverage.
3. **Run `make docker-run`** — show `/docs` in the browser, hit `/predict`.
4. **Open the GitHub Actions tab** — point out the green checks on `ci.yml`.
5. **Show `infra/networking.tf`** — explain VPC + subnets + NAT.
6. **Show `k8s/base/deployment.yaml`** — point out the 3 probes, non-root,
   read-only fs.
7. **Show `k8s/base/hpa.yaml`** — explain min/max replicas and scale behaviour.

## What's next (Phase 2)

See [`phase-2-monitoring.md`](phase-2-monitoring.md). The hooks are already in place:
- ML service exposes `/metrics`.
- `k8s/monitoring/` has the kube-prometheus-stack values, ServiceMonitor,
  alert rules, and a Grafana dashboard.
- All you'll do in Month 2 is `helm install` it and load-test the platform.
