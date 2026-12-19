variable "region" {
  type    = string
  default = "ap-south-1"
}

variable "project" {
  type    = string
  default = "fincore"
}

variable "vpc_cidr" {
  type    = string
  default = "10.20.0.0/16"
}

variable "db_instance_class" {
  type    = string
  default = "db.t4g.micro"
}

variable "db_allocated_storage" {
  type    = number
  default = 20
}

variable "google_client_id" {
  type = string
}

variable "llm_model" {
  type = string
}

variable "llm_base_url" {
  type    = string
  default = "https://api.x.ai/v1"
}

variable "image_tag" {
  type    = string
  default = "latest"
}

variable "api_desired_count" {
  type    = number
  default = 1
}

variable "worker_desired_count" {
  type    = number
  default = 1
}

variable "domain" {
  type    = string
  default = "fin-core.live"
}