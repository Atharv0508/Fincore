resource "aws_cloudwatch_log_group" "app" {
  name              = "/ecs/${var.project}"
  retention_in_days = 14
}

resource "aws_ecs_cluster" "main" {
  name = "${var.project}-cluster"
}

locals {
  image   = "${aws_ecr_repository.backend.repository_url}:${var.image_tag}"
  app_url = "https://${var.domain}"

  common_env = [
    { name = "APP_ENV", value = "production" },
    { name = "GOOGLE_CLIENT_ID", value = var.google_client_id },
    { name = "FRONTEND_ORIGIN", value = local.app_url },
    { name = "LLM_BASE_URL", value = var.llm_base_url },
    { name = "LLM_MODEL", value = var.llm_model },
    { name = "APP_BASE_URL", value = local.app_url },
    { name = "OTEL_EXPORTER_OTLP_ENDPOINT", value = var.otel_endpoint },
    { name = "OTEL_EXPORTER_OTLP_PROTOCOL", value = "http/protobuf" },
  ]

  common_secrets = [
    { name = "DATABASE_URL", valueFrom = aws_ssm_parameter.database_url.arn },
    { name = "JWT_SECRET", valueFrom = aws_ssm_parameter.jwt_secret.arn },
    { name = "ENCRYPTION_KEY", valueFrom = aws_ssm_parameter.encryption_key.arn },
    { name = "LLM_API_KEY", valueFrom = aws_ssm_parameter.llm_api_key.arn },
    { name = "RESEND_API_KEY", valueFrom = aws_ssm_parameter.resend_api_key.arn },
    { name = "OTEL_EXPORTER_OTLP_HEADERS", valueFrom = aws_ssm_parameter.otel_headers.arn },
  ]

  container_base = {
    image       = local.image
    essential   = true
    environment = local.common_env
    secrets     = local.common_secrets
  }

  log_config = {
    for name in ["api", "worker", "migrate"] : name => {
      logDriver = "awslogs"
      options = {
        "awslogs-group"         = aws_cloudwatch_log_group.app.name
        "awslogs-region"        = var.region
        "awslogs-stream-prefix" = name
      }
    }
  }
}

resource "aws_ecs_task_definition" "api" {
  family                   = "${var.project}-api"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = 256
  memory                   = 1024
  execution_role_arn       = aws_iam_role.task_execution.arn

  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "X86_64"
  }

  container_definitions = jsonencode([merge(local.container_base, {
    name             = "api"
    portMappings     = [{ containerPort = 8000, protocol = "tcp" }]
    logConfiguration = local.log_config["api"]
  })])
}

resource "aws_ecs_task_definition" "worker" {
  family                   = "${var.project}-worker"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = 256
  memory                   = 512
  execution_role_arn       = aws_iam_role.task_execution.arn

  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "X86_64"
  }

  container_definitions = jsonencode([merge(local.container_base, {
    name             = "worker"
    command          = ["python", "-m", "app.workers.scheduler"]
    logConfiguration = local.log_config["worker"]
  })])
}

# One-off commands: migrations by default, anything else via run-task.ps1.
resource "aws_ecs_task_definition" "migrate" {
  family                   = "${var.project}-migrate"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = 256
  memory                   = 512
  execution_role_arn       = aws_iam_role.task_execution.arn

  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "X86_64"
  }

  container_definitions = jsonencode([merge(local.container_base, {
    name             = "migrate"
    command          = ["alembic", "upgrade", "head"]
    logConfiguration = local.log_config["migrate"]
  })])
}

resource "aws_ecs_service" "api" {
  name            = "${var.project}-api"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.api.arn
  desired_count   = var.api_desired_count
  launch_type     = "FARGATE"

  health_check_grace_period_seconds  = 60
  deployment_minimum_healthy_percent = 100
  deployment_maximum_percent         = 200

  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }

  network_configuration {
    subnets          = aws_subnet.public[*].id
    security_groups  = [aws_security_group.tasks.id]
    assign_public_ip = true # no NAT gateway: tasks reach PayPal and the LLM directly
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.api.arn
    container_name   = "api"
    container_port   = 8000
  }

  depends_on = [aws_lb_listener_rule.from_cloudfront]
}

resource "aws_ecs_service" "worker" {
  name            = "${var.project}-worker"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.worker.arn
  desired_count   = var.worker_desired_count
  launch_type     = "FARGATE"

  deployment_minimum_healthy_percent = 0
  deployment_maximum_percent         = 100

  network_configuration {
    subnets          = aws_subnet.public[*].id
    security_groups  = [aws_security_group.tasks.id]
    assign_public_ip = true
  }
}