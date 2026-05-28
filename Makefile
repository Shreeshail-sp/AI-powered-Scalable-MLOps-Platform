# =============================================================================
# AI-powered Scalable MLOps Platform — Developer Makefile
#
# Run `make help` to see every command.
# =============================================================================

.DEFAULT_GOAL := help

# Variables ------------------------------------------------------------------
PYTHON          ?= python3
VENV            ?= .venv
PIP             := $(VENV)/bin/pip
PY              := $(VENV)/bin/python
PYTEST          := $(VENV)/bin/pytest
RUFF            := $(VENV)/bin/ruff
UVICORN         := $(VENV)/bin/uvicorn

IMAGE_NAME      ?= mlops-platform/ml-service
IMAGE_TAG       ?= local
IMAGE           := $(IMAGE_NAME):$(IMAGE_TAG)

ML_DIR          := ml_service
APP_MODULE      := app.main:app
PORT            ?= 8000

# Help (the default target) --------------------------------------------------
.PHONY: help
help: ## Show this help message
	@echo ""
	@echo "AI-powered Scalable MLOps Platform"
	@echo "=================================="
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-22s\033[0m %s\n", $$1, $$2}'
	@echo ""

# ---------------------------------------------------------------------------
# Local Python development
# ---------------------------------------------------------------------------

.PHONY: install
install: ## Create a venv and install all Python dependencies
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r $(ML_DIR)/requirements.txt
	$(PIP) install -r $(ML_DIR)/requirements-dev.txt
	@echo ""
	@echo "Done. Activate the venv with: source $(VENV)/bin/activate"

.PHONY: train
train: ## Train the model and save artifact to ml_service/models/
	cd $(ML_DIR) && ../$(PY) -m app.train

.PHONY: run
run: ## Run the FastAPI app locally on $(PORT)
	cd $(ML_DIR) && ../$(UVICORN) $(APP_MODULE) --host 0.0.0.0 --port $(PORT) --reload

.PHONY: test
test: ## Run pytest
	cd $(ML_DIR) && ../$(PYTEST) -v

.PHONY: lint
lint: ## Lint with ruff
	$(RUFF) check $(ML_DIR)

.PHONY: format
format: ## Auto-format with ruff
	$(RUFF) format $(ML_DIR)
	$(RUFF) check --fix $(ML_DIR)

.PHONY: clean
clean: ## Remove venv, model artifacts, caches
	rm -rf $(VENV)
	rm -rf $(ML_DIR)/models/*.joblib
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .ruff_cache -exec rm -rf {} + 2>/dev/null || true

# ---------------------------------------------------------------------------
# Docker
# ---------------------------------------------------------------------------

.PHONY: docker-build
docker-build: ## Build the Docker image
	docker build -t $(IMAGE) -f $(ML_DIR)/Dockerfile $(ML_DIR)

.PHONY: docker-run
docker-run: ## Run the Docker image on $(PORT)
	docker run --rm -p $(PORT):8000 --name ml-service $(IMAGE)

.PHONY: docker-push
docker-push: ## Push the image to a registry (set IMAGE_NAME first)
	docker push $(IMAGE)

.PHONY: compose-up
compose-up: ## Start the local stack via docker-compose
	docker compose up --build -d

.PHONY: compose-down
compose-down: ## Stop the local stack
	docker compose down

.PHONY: compose-logs
compose-logs: ## Tail logs from the local stack
	docker compose logs -f

# ---------------------------------------------------------------------------
# Kubernetes
# ---------------------------------------------------------------------------

.PHONY: k8s-apply
k8s-apply: ## Apply the base k8s manifests to the current cluster
	kubectl apply -k k8s/base

.PHONY: k8s-apply-dev
k8s-apply-dev: ## Apply the dev overlay
	kubectl apply -k k8s/overlays/dev

.PHONY: k8s-delete
k8s-delete: ## Delete the k8s resources
	kubectl delete -k k8s/base

.PHONY: k8s-status
k8s-status: ## Show pods + services in the namespace
	kubectl get pods,svc,hpa -n mlops

# ---------------------------------------------------------------------------
# Terraform
# ---------------------------------------------------------------------------

.PHONY: terraform-init
terraform-init: ## Initialise the Terraform working dir
	cd infra && terraform init

.PHONY: terraform-plan
terraform-plan: ## Preview infra changes
	cd infra && terraform plan

.PHONY: terraform-apply
terraform-apply: ## Apply infra changes (requires confirmation)
	cd infra && terraform apply

.PHONY: terraform-destroy
terraform-destroy: ## Tear down infra (DESTRUCTIVE)
	cd infra && terraform destroy
