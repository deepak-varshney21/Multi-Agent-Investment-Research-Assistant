output "ecr_repository_url" {
  value = aws_ecr_repository.backend.repository_url
}

output "alb_dns_name" {
  value = aws_lb.backend.dns_name
}

output "rds_endpoint" {
  value = aws_db_instance.postgres.address
}

output "frontend_s3_bucket" {
  value = aws_s3_bucket.frontend.id
}

output "cloudfront_domain" {
  value = aws_cloudfront_distribution.frontend.domain_name
}

output "secrets_manager_arn" {
  value = aws_secretsmanager_secret.app_secrets.arn
}
