# Infrastructure (Terraform)

All AWS infrastructure for the MLOps platform — defined as code, reproducible,
and tear-downable in one command.

## What gets created

| Resource | File | Always on? |
| -------- | ---- | ---------- |
| VPC + 4 subnets (2 public + 2 private across 2 AZs) | `networking.tf` | ✅ |
| Internet Gateway + NAT Gateway + route tables | `networking.tf` | ✅ |
| ECR repository for the ML service image | `ecr.tf` | ✅ |
| EKS cluster + managed node group | `eks.tf` | ❌ (opt-in via `enable_eks`) |

> **Why is EKS opt-in?** An EKS control plane costs about **$0.10/hour (~$72/month)** even when idle, plus EC2 worker-node hours. Keeping it off by default means an accidental `terraform apply` on a student AWS account doesn't blow through your free credits.

## Architecture

```
                                 ┌─────────────────────────┐
                                 │       Internet          │
                                 └────────────┬────────────┘
                                              │
                                 ┌────────────▼────────────┐
                                 │  Internet Gateway       │
                                 └────────────┬────────────┘
                                              │
                          ┌──────────────────────────────────────┐
                          │              VPC 10.0.0.0/16         │
                          │                                      │
                          │  ┌────────────┐    ┌────────────┐    │
                          │  │ Public  AZ1│    │ Public  AZ2│    │
                          │  │ 10.0.20/24 │    │ 10.0.21/24 │    │
                          │  │  ALB / NAT │    │            │    │
                          │  └────┬───────┘    └─────┬──────┘    │
                          │       │                  │           │
                          │  ┌────▼───────┐    ┌─────▼──────┐    │
                          │  │ Private AZ1│    │ Private AZ2│    │
                          │  │ 10.0.10/24 │    │ 10.0.11/24 │    │
                          │  │ EKS nodes  │    │ EKS nodes  │    │
                          │  └────────────┘    └────────────┘    │
                          │                                      │
                          └──────────────────────────────────────┘

                          ┌──────────────────────────────────────┐
                          │ ECR: mlops-platform-dev-ml-service   │
                          │   (encrypted, scanned, lifecycled)   │
                          └──────────────────────────────────────┘
```

## Quick start

### 1. Configure AWS credentials

```bash
aws configure
# or export the env vars:
export AWS_ACCESS_KEY_ID=...
export AWS_SECRET_ACCESS_KEY=...
export AWS_DEFAULT_REGION=us-east-1
```

### 2. Copy the example tfvars

```bash
cp terraform.tfvars.example terraform.tfvars
# Edit it — at minimum, decide if you want enable_eks = true or false.
```

### 3. Init + plan + apply

```bash
make terraform-init     # one-time
make terraform-plan     # preview every change
make terraform-apply    # actually create resources
```

Or run from inside `infra/` directly:

```bash
cd infra
terraform init
terraform plan
terraform apply
```

### 4. Get the outputs

After `apply`, Terraform prints:

```
ecr_repository_url    = 123456789012.dkr.ecr.us-east-1.amazonaws.com/mlops-platform-dev-ml-service
eks_cluster_name      = mlops-platform-dev-eks
kubeconfig_command    = aws eks update-kubeconfig --region us-east-1 --name mlops-platform-dev-eks
```

Run the `kubeconfig_command` to point your local `kubectl` at the new cluster.

### 5. Push your first image

```bash
# Authenticate Docker to ECR
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin 123456789012.dkr.ecr.us-east-1.amazonaws.com

# Build, tag, push
make docker-build IMAGE_NAME=123456789012.dkr.ecr.us-east-1.amazonaws.com/mlops-platform-dev-ml-service IMAGE_TAG=v1.0.0
docker push 123456789012.dkr.ecr.us-east-1.amazonaws.com/mlops-platform-dev-ml-service:v1.0.0
```

### 6. Tear it all down

```bash
make terraform-destroy
```

This removes **everything** — VPC, ECR repo (with images), EKS cluster, node groups. Useful when you're not actively demoing to keep your AWS bill near zero.

## Production hardening (Phase 3)

For real production use you should:

- Enable the **S3 + DynamoDB backend** (commented out in `versions.tf`) so multiple devs and CI can collaborate on state safely.
- Use **separate workspaces** for dev/staging/prod (`terraform workspace new prod`) instead of a single `terraform.tfvars`.
- Move the EKS module into a reusable Terraform **module** under `modules/eks/` so you can have multiple clusters.
- Wire up **AWS Config + GuardDuty** for compliance monitoring.
- Use **IAM Roles for Service Accounts (IRSA)** instead of granting node-level permissions.

## Cost cheatsheet

| Resource | Cost |
| -------- | ---- |
| VPC + IGW + route tables | $0 |
| NAT Gateway | ~$0.045/hr (~$32/month) |
| Elastic IP | $0 if attached, $0.005/hr if idle |
| ECR storage | $0.10/GB/month |
| EKS control plane | $0.10/hr (~$72/month) — opt-in |
| 2x t3.small nodes | ~$0.04/hr (~$15/month each) — opt-in |

**Floor (without EKS): ~$32/month.**
**With EKS + 2 nodes: ~$120/month.**

For demos, plan to apply, demo, destroy. Don't leave it running.
