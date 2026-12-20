# Real value is set out-of-band (never in Terraform state or git).
resource "aws_ssm_parameter" "resend_api_key" {
  name  = "/${var.project}/resend_api_key"
  type  = "SecureString"
  value = "not-set-yet"

  lifecycle {
    ignore_changes = [value]
  }
}