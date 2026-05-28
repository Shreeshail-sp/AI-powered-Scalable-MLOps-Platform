# =============================================================================
# outputs.tf — values printed after `terraform apply` and consumed by CI.
# =============================================================================

output "vpc_id" {
  description = "ID of the VPC."
  value       = aws_vpc.main.id
}

output "private_subnet_ids" {
  description = "IDs of the private subnets (k8s nodes / RDS / etc. live here)."
  value       = aws_subnet.private[*].id
}

output "public_subnet_ids" {
  description = "IDs of the public subnets (NAT GW / ALB live here)."
  value       = aws_subnet.public[*].id
}

output "ecr_repository_url" {
  description = "Push images here: $(aws ecr get-login-password ...) and `docker push <url>:<tag>`."
  value       = aws_ecr_repository.ml_service.repository_url
}

output "ecr_repository_arn" {
  description = "Use this in IAM policies for the CI workflow + EKS node role."
  value       = aws_ecr_repository.ml_service.arn
}

output "eks_cluster_name" {
  description = "Name of the EKS cluster (null if disabled)."
  value       = var.enable_eks ? aws_eks_cluster.main[0].name : null
}

output "eks_cluster_endpoint" {
  description = "EKS API server endpoint (null if disabled)."
  value       = var.enable_eks ? aws_eks_cluster.main[0].endpoint : null
}

output "kubeconfig_command" {
  description = "Run this command to point your local kubectl at the new cluster."
  value = var.enable_eks ? format(
    "aws eks update-kubeconfig --region %s --name %s",
    var.aws_region,
    aws_eks_cluster.main[0].name
  ) : "EKS is disabled — set enable_eks=true to provision the cluster."
}
