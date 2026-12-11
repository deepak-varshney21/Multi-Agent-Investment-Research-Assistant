# AWS Cloud Deployment Guide — The Research Desk

> **Note:** Infrastructure as Code templates are provided in `infra/terraform/` and `infra/ecs/`. No live AWS resources are provisioned automatically without explicit approval.

---

## Target AWS Architecture

- **Frontend:** Amazon S3 (private bucket with Origin Access Control) + Amazon CloudFront (HTTPS CDN + SPA 404→`/index.html` fallback)
- **Backend API & LangGraph Workers:** Amazon ECS with AWS Fargate (private subnets) behind an Application Load Balancer (HTTPS via AWS Certificate Manager)
- **Container Registry:** Amazon ECR (`research-desk-backend`) with image vulnerability scanning
- **Database:** Amazon RDS for PostgreSQL 16 (Multi-AZ, private subnet, encrypted storage, `publicly_accessible = false`)
- **Secrets:** AWS Secrets Manager (`research-desk/production/env`) injected into ECS tasks via IAM least-privilege execution role
- **Monitoring:** Amazon CloudWatch Logs (`/ecs/research-desk-backend`) & Container Insights

## Why Terraform?

Terraform (`infra/terraform/`) was selected over AWS CDK for declarative state inspection (`terraform plan`), explicit least-privilege security group definitions, zero Node/CDK bootstrap runtime requirements, and clean modular separation (`network.tf`, `rds.tf`, `ecs.tf`, `s3_cloudfront.tf`, `secrets.tf`).

---

## Step-by-Step Deployment Guide

### 1. Provision Core Infrastructure (Terraform)
```bash
cd infra/terraform
terraform init
terraform plan -var="acm_certificate_arn=<YOUR_ACM_CERT_ARN>" -var="frontend_domain=https://<YOUR_DOMAIN>"
# Review plan carefully before applying:
terraform apply -var="acm_certificate_arn=<YOUR_ACM_CERT_ARN>" -var="frontend_domain=https://<YOUR_DOMAIN>"
```

### 2. Populate Secrets in AWS Secrets Manager
Store JSON keys (`DATABASE_URL`, `JWT_SECRET_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY`, `GROQ_API_KEY`, `NEWS_API_KEY`, `TAVILY_API_KEY`) in the created `aws_secretsmanager_secret` via AWS Console or AWS CLI (never commit secrets into Git or Terraform `.tfvars`).

### 3. Build & Push Backend Image to Amazon ECR
```bash
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <AWS_ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com

docker build -f backend/Dockerfile -t research-desk-backend:latest .
docker tag research-desk-backend:latest <AWS_ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/research-desk-backend:latest
docker push <AWS_ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/research-desk-backend:latest
```

### 4. Register ECS Task Definition & Roll Out Service
Update placeholders in `infra/ecs/backend-task-definition.json` and deploy:
```bash
aws ecs register-task-definition --cli-input-json file://infra/ecs/backend-task-definition.json
aws ecs update-service --cluster research-desk-production --service research-desk-backend-svc --force-new-deployment
```

### 5. Build & Deploy Frontend to S3 + CloudFront
```bash
VITE_API_BASE_URL="https://<ALB_OR_API_DOMAIN>" npm run build
aws s3 sync dist/ s3://<FRONTEND_S3_BUCKET>/ --delete
aws cloudfront create-invalidation --distribution-id <DISTRIBUTION_ID> --paths "/*"
```

## Rollback Procedure

1. **Backend Rollback:** Re-deploy the previous immutable ECR image digest (`research-desk-backend:<previous-sha>`) via `aws ecs update-service --task-definition research-desk-backend:<previous-revision>`.
2. **Database Rollback:** Restore RDS automated snapshot or run `alembic downgrade -1` inside a one-off ECS Fargate task.
3. **Frontend Rollback:** Re-sync previous build artifact to S3 and invalidate CloudFront cache.
