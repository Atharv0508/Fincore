variable "otel_endpoint" {
  type        = string
  default     = ""
  description = "Grafana Cloud OTLP endpoint. Empty disables telemetry."
}

# Real value (the auth header) is set out-of-band, like the other secrets.
resource "aws_ssm_parameter" "otel_headers" {
  name  = "/${var.project}/otel_headers"
  type  = "SecureString"
  value = "not-set-yet"
  lifecycle {
    ignore_changes = [value]
  }
}