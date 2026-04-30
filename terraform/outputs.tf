output "mcp_server_url" {
  description = "The MCP endpoint URL to paste into Claude's custom connector settings."
  value       = "${aws_lambda_function_url.gsc_mcp.function_url}mcp"
}

output "function_url" {
  description = "Raw Lambda Function URL (without /mcp path)."
  value       = aws_lambda_function_url.gsc_mcp.function_url
}

output "ecr_repository_url" {
  description = "ECR repository URL for manual image pushes."
  value       = aws_ecr_repository.gsc_mcp.repository_url
}

output "lambda_function_name" {
  description = "Lambda function name."
  value       = aws_lambda_function.gsc_mcp.function_name
}

output "secret_arn" {
  description = "ARN of the Secrets Manager secret holding Google credentials."
  value       = aws_secretsmanager_secret.google_credentials.arn
  sensitive   = true
}
