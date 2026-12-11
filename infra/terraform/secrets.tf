resource "aws_secretsmanager_secret" "app_secrets" {
  name        = "${var.project_name}/${var.environment}/env"
  description = "Production credentials for The Research Desk (populate via AWS CLI/Console, never in Terraform state/Git)"
}
