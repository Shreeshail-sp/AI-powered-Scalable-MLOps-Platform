# =============================================================================
# ecr.tf — Container registry for the ML service image.
# =============================================================================

resource "aws_ecr_repository" "ml_service" {
  name                 = "${local.name_prefix}-ml-service"
  image_tag_mutability = "MUTABLE"

  # Scan every pushed image for known CVEs.
  image_scanning_configuration {
    scan_on_push = true
  }

  encryption_configuration {
    encryption_type = "AES256"
  }

  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-ecr"
  })
}

# Lifecycle policy: keep the most recent 10 images, expire older ones.
# Without this, ECR fills up over time and costs add up.
resource "aws_ecr_lifecycle_policy" "ml_service" {
  repository = aws_ecr_repository.ml_service.name

  policy = jsonencode({
    rules = [
      {
        rulePriority = 1
        description  = "Keep 10 most recent images"
        selection = {
          tagStatus   = "any"
          countType   = "imageCountMoreThan"
          countNumber = 10
        }
        action = {
          type = "expire"
        }
      }
    ]
  })
}
