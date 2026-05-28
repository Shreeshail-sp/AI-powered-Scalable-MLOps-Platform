# Phase 2 — Monitoring, Scaling & Automated Recovery

**Status:** 🟡 Scaffolded — implement during Month 2
**Submission deliverables:** see [Submission checklist](#submission-checklist)

---

## Goal

Make the platform **observable**, **scalable under load**, and **self-healing**.
By the end of this phase, anyone should be able to look at a Grafana dashboard
and answer "is the service healthy?" without grepping logs.

## What's already wired up

The Phase 1 deliverable already prepared the ground:

- ML service exposes Prometheus metrics on `/metrics` ([`app/main.py`](../ml_service/app/main.py)).
- Pod template annotations tell Prometheus to scrape (`prometheus.io/scrape: "true"`).
- HPA is configured for CPU + memory ([`k8s/base/hpa.yaml`](../k8s/base/hpa.yaml)).
- Rolling updates with health probes are already enforcing safe deploys.

So Phase 2 is mostly **install + configure + verify**.

## What you'll build

### 1. Install the monitoring stack

[`k8s/monitoring/`](../k8s/monitoring/) contains everything you need.

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update

helm install monitoring prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --create-namespace \
  --values k8s/monitoring/values.yaml

kubectl apply -f k8s/monitoring/servicemonitor.yaml
kubectl apply -f k8s/monitoring/alerting-rules.yaml
```

### 2. Centralised logging (Loki)

The lighter-weight alternative to ELK. Same query language as Prometheus
(`logql`), integrates with Grafana out of the box.

```bash
helm repo add grafana https://grafana.github.io/helm-charts
helm install loki grafana/loki-stack \
  --namespace monitoring \
  --set grafana.enabled=false \
  --set promtail.enabled=true
```

Add a Loki datasource in Grafana (`http://loki:3100`) and you can query pod
logs from the same UI as your metrics.

### 3. Self-healing — already done

Kubernetes' built-in primitives handle most self-healing for free:
- **livenessProbe** restarts hung pods.
- **readinessProbe** stops sending traffic to bad pods.
- **HPA** spawns replacements under load.
- **topologySpreadConstraints** survives node failures.

Verify it works by **chaos-testing**:

```bash
# Kill a pod — k8s should bring it back in seconds
kubectl -n mlops-dev delete pod -l app=ml-service --field-selector status.phase=Running --grace-period=0 --force

# Drain a node — pods should reschedule to other nodes
kubectl drain <node-name> --ignore-daemonsets --delete-emptydir-data
```

### 4. Automated rollback

Already implemented in [`.github/workflows/deploy.yml`](../.github/workflows/deploy.yml):

```yaml
- name: Smoke test
  run: kubectl port-forward ... && curl /healthz

- name: Rollback on failure
  if: failure()
  run: kubectl rollout undo deployment/ml-service
```

For more sophisticated progressive delivery, install **Argo Rollouts** or
**Flagger** in Phase 3.

### 5. Alert routing

Edit [`k8s/monitoring/values.yaml`](../k8s/monitoring/values.yaml) and uncomment the
`slack_configs` blocks under `alertmanager.config.receivers`. Get an
[Incoming Webhook URL from Slack](https://api.slack.com/messaging/webhooks)
and paste it.

Test that alerts fire:

```bash
# Scale ml-service to 0 — should trigger MLServiceDown after 2 min
kubectl scale deployment/ml-service -n mlops-dev --replicas=0
# Wait 2 minutes, check Slack
# Then scale back up
kubectl scale deployment/ml-service -n mlops-dev --replicas=2
```

### 6. Load testing

Install [k6](https://k6.io/) and run:

```bash
bash scripts/load_test.sh
```

Watch Grafana to see HPA spawn pods as RPS climbs. Capture before/after
screenshots for the submission.

## Submission checklist

| Required deliverable                                | Where to find it / write it                        | Status |
| --------------------------------------------------- | -------------------------------------------------- | :----: |
| Monitoring dashboard demo / screenshots             | Grafana → Dashboards → "MLOps Platform — ML Service" | TODO |
| Kubernetes auto-scaling and rollback workflows      | `k8s/base/hpa.yaml` + `.github/workflows/deploy.yml` | ✅ Already in place |
| Alerting and logging setup                          | `k8s/monitoring/{values.yaml,alerting-rules.yaml}` + Loki | TODO |
| Load testing report                                 | Run `scripts/load_test.sh`, screenshot Grafana     | TODO |
| Updated deployment documentation                    | This file                                          | ✅ |

## Common questions

### "Why Prometheus + Grafana instead of CloudWatch?"

CloudWatch is fine for AWS-native monitoring but isn't portable. The same
Prometheus stack runs on EKS, GKE, AKS, on-prem k8s, or even Docker — making
your skills transferable. It also has richer query language (PromQL) and
costs $0 (vs. CloudWatch's per-metric pricing).

### "Why Loki instead of full ELK?"

Loki indexes labels, not log content — making it 10× cheaper for the same
volume. ELK is more powerful for full-text search, but for an MLOps platform
where most queries are "show me logs from this pod in the last 5 min", Loki
wins on cost and operational simplicity.

### "Should I use the AWS-managed Prometheus / Grafana?"

For production, yes. They're called **Amazon Managed Prometheus (AMP)** and
**Amazon Managed Grafana (AMG)**. Same APIs, no operational burden, but cost
~$30/month. For learning, the self-hosted stack is fine.

## What's next (Phase 3)

See [`phase-3-production.md`](phase-3-production.md). Phase 3 adds security,
multi-environment workflows, and MLflow for model versioning.
