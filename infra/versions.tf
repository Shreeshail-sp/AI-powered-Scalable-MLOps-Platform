# =============================================================================
# versions.tf — pin Terraform + provider versions for reproducible builds.
# =============================================================================

terraform {
  required_version = ">= 1.6.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.50"
    }
  }

  # Recommended once you go to production: store state in S3 + DynamoDB
  # so multiple devs / CI can collaborate safely.
  #
  # backend "s3" {
  #   bucket         = "shreeshail-mlops-terraform-state"
  #   key            = "mlops-platform/terraform.tfstate"
  #   region         = "us-east-1"
  #   dynamodb_table = "terraform-state-lock"
  #   encrypt        = true
  # }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      ManagedBy = "terraform"
      Project   = var.project_name
    }
  }
}
