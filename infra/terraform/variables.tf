variable "aws_region" {
  type        = string
  description = "AWS region for deployment"
  default     = "us-east-1"
}

variable "environment" {
  type        = string
  description = "Deployment environment"
  default     = "production"
}

variable "project_name" {
  type    = string
  default = "research-desk"
}

variable "db_name" {
  type    = string
  default = "research_desk"
}

variable "db_username" {
  type    = string
  default = "research_user"
}

variable "db_instance_class" {
  type    = string
  default = "db.t4g.micro"
}

variable "acm_certificate_arn" {
  type        = string
  description = "ACM certificate ARN for HTTPS ALB listener"
  default     = ""
}

variable "frontend_domain" {
  type        = string
  description = "Allowed HTTPS origin for CORS"
  default     = "https://app.theresearchdesk.example.com"
}
