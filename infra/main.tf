# =============================================================================
# main.tf — root configuration.
#
# All resources live in their own files (networking.tf, ecr.tf, eks.tf) for
# readability. This file just sets local values that the others reference.
# =============================================================================

locals {
  name_prefix = "${var.project_name}-${var.environment}"

  common_tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "terraform"
    Owner       = "shreeshail-padadali"
    GitRepo     = "Shreeshail-sp/AI-powered-Scalable-MLOps-Platform"
  }
}
