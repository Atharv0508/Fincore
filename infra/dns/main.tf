variable "domain" {
  type    = string
  default = "fin-core.live"
}

resource "aws_route53_zone" "main" {
  name    = var.domain
  comment = "fincore public zone (separate stack, survives app teardown)"
}

output "name_servers" {
  value = aws_route53_zone.main.name_servers
}