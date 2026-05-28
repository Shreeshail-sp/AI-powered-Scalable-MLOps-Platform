# Phase 3 — Production Optimization, Security & Final Deployment

**Status:** 🟡 Scaffolded — implement during Month 3
**Submission deliverables:** see [Submission checklist](#submission-checklist)

---

## Goal

Take the platform from "demo-ready" to "production-grade": add security
guardrails, multi-environment promotion, model registry, and the
observability + compliance you'd want before letting real users hit your
service.

## What's already in place

Phase 1 didn't cut corners on security. From day one we already have:
- Non-root container user (`uid=1000`).
- Read-only root filesystem.
- Dropped Linux capabilities (`drop: ["ALL"]`).
- `seccompProfile: RuntimeDefault`.
- ECR image scanning on push.
- Encrypted ECR storage (AES256).
- TLS-terminated Ingress.
- Multi-stage Dockerfile (no build tools in the final image).

Phase 3 builds on top of that.

## What you'll build

### 1. Network policies

Lock down pod-to-pod traffic so a compromised pod can't reach the
Kubernetes API or other namespaces.

```yaml
# k8s/security/network-policy.yaml — TODO in Phase 3
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: ml-service-default-deny
  namespace: mlops-prod
spec:
  podSelector:
    matchLabels:
      app: ml-service
  policyTypes: [Ingress, Egress]
  ingress:
    - from:
        - namespaceSelector:
            matchLabels:
              name: ingress-nginx
      ports:
        - protocol: TCP
          port: 8000
  egress:
    # Allow DNS
    - to:
        - namespaceSelector: {}
          podSelector:
            matchLabels:
              k8s-app: kube-dns
      ports:
        - protocol: UDP
          port: 53
```

### 2. RBAC for service accounts

The service should run as its own ServiceAccount with the minimum permissions
it needs (in our case, **none** — the API doesn't talk to the k8s API).

```yaml
# k8s/security/rbac.yaml — TODO
apiVersion: v1
kind: ServiceAccount
metadata:
  name: ml-service
  namespace: mlops-prod
automountServiceAccountToken: false   # don't mount k8s API creds
```

Then add `serviceAccountName: ml-service` to the Deployment spec.

### 3. Secrets management

For Phase 1+2 we used a ConfigMap. For Phase 3, sensitive values move to
**Kubernetes Secrets** (or upgrade to **HashiCorp Vault** / **AWS Secrets Manager**).

```yaml
# k8s/base/secret.yaml.example
apiVersion: v1
kind: Secret
metadata:
  name: ml-service-secrets
  namespace: mlops-prod
type: Opaque
stringData:
  # API key for an external feature store, etc.
  EXTERNAL_API_KEY: replace-me
```

For real production, use **External Secrets Operator** or **Vault Agent
Injector** so secrets never live in git, even base64-encoded.

### 4. Multi-environment promotion

[`k8s/overlays/{dev,staging,prod}/`](../k8s/overlays/) is already set up.
Phase 3 adds:
- **GitHub Environments** with required reviewers for `staging` and `prod`.
- **Promotion workflow**: deploy to dev on every commit, to staging on
  manual approval, to prod via signed release tags.
- **Canary deployments** with Argo Rollouts or Flagger.

### 5. Model versioning with MLflow

Today, the model is baked into the image at build time. That works for
demos but breaks down when you want:
- A/B testing two model versions side by side.
- Reverting to an older model without rebuilding the image.
- Tracking which model produced which predictions in your logs.

The fix is **MLflow**:

```bash
# Install MLflow on the cluster
helm install mlflow community-charts/mlflow \
  --namespace mlflow --create-namespace \
  --set backendStore.postgres.enabled=true \
  --set artifactRoot.s3.enabled=true \
  --set artifactRoot.s3.bucket=mlops-platform-mlflow-artifacts
```

Then refactor `ml_service/app/model.py`:

```python
import mlflow
mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI"))
model = mlflow.sklearn.load_model(f"models:/iris/{settings.model_version}")
```

Now `MODEL_VERSION=2` env var swaps the model with no rebuild.

### 6. Resource & deployment optimisation

- **CPU pinning + Guaranteed QoS class** for prod pods (set `requests == limits`).
- **PodDisruptionBudget** to keep N pods alive during voluntary disruptions:

```yaml
# k8s/base/pdb.yaml — TODO
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: ml-service
  namespace: mlops-prod
spec:
  minAvailable: 2
  selector:
    matchLabels:
      app: ml-service
```

- **Cluster autoscaler** so when HPA hits maxReplicas, EKS can spin up new nodes.

### 7. Compliance + audit

- Enable **EKS audit logs** → CloudWatch Logs (already set in `eks.tf`).
- Set up **AWS Config** rules for compliance checks.
- Run [**kube-bench**](https://github.com/aquasecurity/kube-bench) periodically
  for CIS Kubernetes Benchmark scoring.
- Run [**Trivy**](https://trivy.dev/) scans in CI for image vulnerabilities.

## Submission checklist

| Required deliverable                              | Where to find it                                  | Status |
| ------------------------------------------------- | ------------------------------------------------- | :----: |
| Fully deployed production-ready MLOps platform    | EKS + ECR + monitoring + MLflow stack             | TODO |
| Final GitHub repository                           | This repo                                         | ✅ |
| Demo walkthrough video                            | Record after Phase 3 is complete                  | TODO |
| Monitoring and deployment showcase                | Grafana screenshots + `kubectl rollout` demo      | TODO |
| Final architecture, security, and deployment docs | `docs/architecture.md` + this file + Phase 3 PR  | Architecture ✅, security additions TODO |

## "Production-grade" definition

For this project, "production-grade" means the platform can:

- ☐ Survive a single-node failure with zero downtime.
- ☐ Survive a single-AZ failure with zero downtime.
- ☐ Auto-recover from a bad deploy in < 60 s (rollback workflow).
- ☐ Auto-scale from 2 → 10 pods under load in < 90 s.
- ☐ Alert on Slack within 2 min of an SLO breach.
- ☐ Be torn down + rebuilt from scratch in < 15 min via Terraform.
- ☐ Pass a CIS Kubernetes Benchmark scan with score ≥ 7/10.
- ☐ Track which model version produced each prediction in the logs.
- ☐ Have zero secrets in git history.

Each box is a real test you can run in your demo.

## Roadmap beyond Phase 3 (optional, for going beyond the spec)

- **Service mesh** (Istio / Linkerd) — mTLS between pods, retries, timeouts.
- **Progressive delivery** — Argo Rollouts canary or blue/green.
- **Chaos engineering** — Litmus or Chaos Mesh, run as a scheduled CronJob.
- **Cost optimisation** — Karpenter for smarter node provisioning.
- **GitOps** — Argo CD or Flux to make k8s state declarative.
