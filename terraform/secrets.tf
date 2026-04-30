resource "aws_secretsmanager_secret" "google_credentials" {
  name                    = "${local.name_prefix}/google-credentials"
  description             = "Google OAuth credentials for the GSC MCP Lambda function."
  recovery_window_in_days = 7
}

resource "aws_secretsmanager_secret_version" "google_credentials" {
  secret_id = aws_secretsmanager_secret.google_credentials.id

  secret_string = jsonencode({
    client_id     = var.google_client_id
    client_secret = var.google_client_secret
    refresh_token = var.google_refresh_token
  })

  lifecycle {
    ignore_changes = [secret_string]
  }
}
