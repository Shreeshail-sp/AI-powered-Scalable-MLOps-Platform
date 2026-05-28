<div align="center">

# AI-powered Scalable MLOps Platform

### Production-grade automation for ML model deployment — from `git push` to live, scaled, monitored API in minutes.

[![CI](https://github.com/Shreeshail-sp/AI-powered-Scalable-MLOps-Platform/actions/workflows/ci.yml/badge.svg)](https://github.com/Shreeshail-sp/AI-powered-Scalable-MLOps-Platform/actions/workflows/ci.yml)
[![Docker](https://img.shields.io/badge/Container-Docker-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![Kubernetes](https://img.shields.io/badge/Orchestration-Kubernetes-326CE5?logo=kubernetes&logoColor=white)](https://kubernetes.io/)
[![Terraform](https://img.shields.io/badge/IaC-Terraform-7B42BC?logo=terraform&logoColor=white)](https://www.terraform.io/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/License-MIT-22d3ee)](LICENSE)

</div>

---

## What this is

A **DevOps-focused MLOps platform** that automates the full lifecycle of a machine-learning service: training, packaging, testing, deployment, scaling, monitoring, and recovery.

You push code → CI runs → a Docker image is built → it's deployed to Kubernetes → it auto-scales under load → it's monitored 24/7 → if it crashes, it heals → if a deploy is bad, it rolls back. **Zero manual steps.**

The reference ML model in this repo is a tiny Iris flower classifier — but the platform is **model-agnostic**. Swap in any scikit-learn / PyTorch / TensorFlow model in [`ml_service/app/model.py`](ml_service/app/model.py) and the entire pipeline still works.

## Architecture

```
       ┌──────────────────┐
       │  Developer pushes│
       │  code to GitHub  │
       └────────┬─────────┘
                │
                ▼
   ┌────────────────────────┐
   │   GitHub Actions CI    │
   │  • ruff lint           │
   │  • pytest              │
   │  • build Docker image  │
   │  • push to ECR / GHCR  │
   └────────┬───────────────┘
            │
            ▼
   ┌────────────────────────┐         ┌─────────────────────────┐
   │   Kubernetes Cluster   │◄────────│   Terraform-provisioned │
   │     (EKS on AWS)       │         │   VPC + EKS + ECR       │
   │                        │         └─────────────────────────┘
   │  ┌──────────────────┐  │
   │  │ FastAPI Pods     │  │         ┌─────────────────────────┐
   │  │ (HPA-managed)    │◄─┼─────────│  Prometheus + Grafana   │
   │  └──────────────────┘  │         │  (Phase 2 — monitoring) │
   │                        │         └─────────────────────────┘
   │  ┌──────────────────┐  │
   │  │ Service +        │  │         ┌─────────────────────────┐
   │  │ Ingress          │◄─┼─────────│  ELK Stack (Phase 2)    │
   │  └──────────────────┘  │         │  centralised logging    │
   └────────────────────────┘         └─────────────────────────┘
                │
                ▼
       ┌──────────────────┐
       │   End user hits  │
       │   /predict API   │
       └──────────────────┘
```

See [`docs/architecture.md`](docs/architecture.md) for the full diagram and data-flow walkthrough.

## Project phases

This project is delivered in **three monthly phases**, each with a concrete deliverable.

| Phase | Month | Focus | Status | Docs |
| ----- | ----- | ----- | ------ | ---- |
| **1** | 1 | Infrastructure + CI/CD foundation | ✅ **Complete** | [`docs/phase-1-cicd.md`](docs/phase-1-cicd.md) |
| **2** | 2 | Monitoring, scaling, recovery | 🟡 Scaffolded | [`docs/phase-2-monitoring.md`](docs/phase-2-monitoring.md) |
| **3** | 3 | Security, multi-env, production hardening | 🟡 Scaffolded | [`docs/phase-3-production.md`](docs/phase-3-production.md) |

## Tech stack

| Layer | Tools |
| ----- | ----- |
| **API & ML** | Python 3.11, FastAPI, scikit-learn, joblib, Pydantic |
| **Containers** | Docker (multi-stage build) |
| **Orchestration** | Kubernetes (EKS), Kustomize |
| **IaC** | Terraform (AWS provider) |
| **CI/CD** | GitHub Actions |
| **Registry** | Amazon ECR (or GitHub Container Registry as fallback) |
| **Monitoring** *(Phase 2)* | Prometheus, Grafana, ELK |
| **Secrets** *(Phase 3)* | Kubernetes Secrets (Vault upgrade path documented) |
| **Model registry** *(Phase 3)* | MLflow |

## Quick start (5 minutes, on your laptop)

You don't need AWS or Kubernetes to try this locally.

### Prerequisites
- Python 3.11+
- Docker (optional but recommended)
- `make` (Linux/macOS — Windows users: use the commands inside `Makefile` directly)

### 1. Clone and install

```bash
git clone https://github.com/Shreeshail-sp/AI-powered-Scalable-MLOps-Platform.git
cd AI-powered-Scalable-MLOps-Platform
make install        # creates venv + installs deps
```

### 2. Train the model

```bash
make train          # writes ml_service/models/iris.joblib
```

### 3. Run the API

```bash
make run            # starts FastAPI on http://localhost:8000
```

Open <http://localhost:8000/docs> for the auto-generated Swagger UI.

### 4. Hit the API

```bash
curl -X POST http://localhost:8000/predict \
  -H 'Content-Type: application/json' \
  -d '{"sepal_length": 5.1, "sepal_width": 3.5, "petal_length": 1.4, "petal_width": 0.2}'
```

You'll get back something like:

```json
{
  "prediction": "setosa",
  "class_id": 0,
  "probabilities": {"setosa": 0.97, "versicolor": 0.02, "virginica": 0.01},
  "model_version": "1.0.0"
}
```

### 5. Run with Docker

```bash
make docker-build
make docker-run
```

Same endpoint, now containerised. This is exactly what gets pushed to ECR by CI.

### 6. Run tests

```bash
make test
```

## Repository layout

```
AI-powered-Scalable-MLOps-Platform/
├── ml_service/              # The FastAPI ML application
│   ├── app/                 # Source: main.py, model.py, schemas.py, train.py
│   ├── tests/               # pytest suite
│   ├── models/              # Trained model artifacts (.joblib)
│   ├── Dockerfile           # Multi-stage build
│   └── requirements*.txt
│
├── infra/                   # Terraform — VPC, EKS, ECR
│   ├── main.tf
│   ├── networking.tf
│   ├── ecr.tf
│   ├── eks.tf               # commented by default to avoid surprise charges
│   └── ...
│
├── k8s/                     # Kubernetes manifests
│   ├── base/                # Deployment, Service, HPA, Ingress
│   ├── overlays/{dev,staging,prod}/  # Kustomize overlays
│   └── monitoring/          # Phase 2 — Prometheus/Grafana values
│
├── .github/workflows/       # CI/CD
│   ├── ci.yml               # lint + test on every PR
│   ├── docker-publish.yml   # build + push image on main
│   └── deploy.yml           # apply k8s manifests on tag
│
├── docs/                    # Architecture + per-phase guides
├── scripts/                 # Helper shell scripts
├── docker-compose.yml       # Local dev stack
├── Makefile                 # All common commands
└── README.md                # You are here
```

## Common commands

```bash
make install         # Create venv + install all Python deps
make train           # Train the model and save artifact
make run             # Run FastAPI locally
make test            # Run pytest
make lint            # Run ruff
make format          # Format with ruff
make docker-build    # Build the Docker image
make docker-run      # Run the container
make compose-up      # Start the full local stack
make compose-down    # Stop it
make k8s-apply       # Apply k8s manifests (requires kubectl + cluster)
make terraform-init  # Init Terraform
make terraform-plan  # Preview infra changes
make clean           # Remove venv, model artifacts, __pycache__
```

## Live demo (after Phase 1 deploy)

Once the platform is deployed to EKS:

- **API:** `https://api.<your-domain>/predict`
- **Swagger docs:** `https://api.<your-domain>/docs`
- **Grafana** *(Phase 2)*: `https://grafana.<your-domain>`
- **Health check:** `https://api.<your-domain>/healthz`

## License

[MIT](LICENSE) © 2026 Shreeshail Shivppa Padadali

---

<div align="center">
  <sub>
    Built by <a href="https://github.com/Shreeshail-sp">Shreeshail Padadali</a>
    · <a href="https://shreeshail-sp.github.io/Portfolio/">Portfolio</a>
    · <a href="https://www.linkedin.com/in/shreeshail-padadali/">LinkedIn</a>
  </sub>
</div>
