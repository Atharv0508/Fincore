resource "random_password" "jwt_secret" {
  length  = 64
  special = false
}

resource "random_password" "encryption" {
  length  = 32
  special = false
}

locals {
  # A Fernet key is 32 bytes as URL-safe base64 (44 characters with padding).
  encryption_key = replace(replace(base64encode(random_password.encryption.result), "+", "-"), "/", "_")
  database_url   = "postgresql+asyncpg://${aws_db_instance.main.username}:${random_password.db.result}@${aws_db_instance.main.address}:${aws_db_instance.main.port}/${aws_db_instance.main.db_name}?ssl=require"
}

resource "aws_ssm_parameter" "database_url" {
  name  = "/${var.project}/database_url"
  type  = "SecureString"
  value = local.database_url
}

resource "aws_ssm_parameter" "jwt_secret" {
  name  = "/${var.project}/jwt_secret"
  type  = "SecureString"
  value = random_password.jwt_secret.result
}

resource "aws_ssm_parameter" "encryption_key" {
  name  = "/${var.project}/encryption_key"
  type  = "SecureString"
  value = local.encryption_key
}

resource "aws_ssm_parameter" "llm_api_key" {
  name  = "/${var.project}/llm_api_key"
  type  = "SecureString"
  value = "set-me-with-the-aws-cli"

  lifecycle {
    ignore_changes = [value]
  }
}