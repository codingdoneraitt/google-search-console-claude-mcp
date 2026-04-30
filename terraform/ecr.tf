resource "aws_ecr_repository" "gsc_mcp" {
  name                 = local.name_prefix
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }

  encryption_configuration {
    encryption_type = "AES256"
  }
}

resource "aws_ecr_lifecycle_policy" "gsc_mcp" {
  repository = aws_ecr_repository.gsc_mcp.name

  policy = jsonencode({
    rules = [
      {
        rulePriority = 1
        description  = "Keep last 5 images"
        selection = {
          tagStatus   = "any"
          countType   = "imageCountMoreThan"
          countNumber = 5
        }
        action = { type = "expire" }
      }
    ]
  })
}

# Build the Docker image and push it to ECR.
# Triggered whenever the source hash changes.
resource "null_resource" "docker_build_push" {
  triggers = {
    # Re-build when source files change
    source_hash = sha256(join("", [
      filesha256("${path.module}/../app/main.py"),
      filesha256("${path.module}/../app/server.py"),
      filesha256("${path.module}/../app/requirements.txt"),
      filesha256("${path.module}/../app/Dockerfile"),
    ]))
    ecr_url = aws_ecr_repository.gsc_mcp.repository_url
  }

  provisioner "local-exec" {
    working_dir = "${path.module}/.."
    command     = <<-EOT
      set -euo pipefail
      echo "==> Authenticating to ECR..."
      aws ecr get-login-password --region ${var.aws_region} \
        | docker login --username AWS --password-stdin ${aws_ecr_repository.gsc_mcp.repository_url}

      echo "==> Building image..."
      docker buildx build \
        --platform linux/amd64 \
        --tag ${aws_ecr_repository.gsc_mcp.repository_url}:${var.image_tag} \
        --tag ${aws_ecr_repository.gsc_mcp.repository_url}:${formatdate("YYYYMMDDhhmmss", timestamp())} \
        ./app

      echo "==> Pushing image..."
      docker push ${aws_ecr_repository.gsc_mcp.repository_url}:${var.image_tag}
      echo "==> Push complete."
    EOT
  }

  depends_on = [aws_ecr_repository.gsc_mcp]
}
