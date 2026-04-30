resource "aws_lambda_function" "gsc_mcp" {
  function_name = local.name_prefix
  role          = aws_iam_role.lambda_exec.arn
  package_type  = "Image"
  image_uri     = "${aws_ecr_repository.gsc_mcp.repository_url}:${var.image_tag}"

  memory_size = var.lambda_memory_mb
  timeout     = var.lambda_timeout_seconds

  # RESPONSE_STREAM is required for MCP streamable-http
  invoke_mode = "RESPONSE_STREAM"

  environment {
    variables = {
      GOOGLE_CREDENTIALS_SECRET_NAME = aws_secretsmanager_secret.google_credentials.name
      AWS_REGION_NAME                = var.aws_region
      PORT                           = "8080"
      HOST                           = "0.0.0.0"
    }
  }

  depends_on = [
    aws_iam_role_policy_attachment.lambda_basic,
    aws_iam_role_policy_attachment.lambda_secrets,
    null_resource.docker_build_push,
  ]
}

# Public Function URL — no auth so Claude.ai can connect directly.
# Restrict access via network controls if needed.
resource "aws_lambda_function_url" "gsc_mcp" {
  function_name      = aws_lambda_function.gsc_mcp.function_name
  authorization_type = "NONE"
  invoke_mode        = "RESPONSE_STREAM"

  cors {
    allow_credentials = false
    allow_origins     = ["*"]
    allow_methods     = ["POST", "GET", "OPTIONS"]
    allow_headers     = ["content-type", "mcp-session-id"]
    max_age           = 300
  }
}

resource "aws_cloudwatch_log_group" "gsc_mcp" {
  name              = "/aws/lambda/${aws_lambda_function.gsc_mcp.function_name}"
  retention_in_days = 14
}
