# ============================================================================
# H62 Persistence Layer - Variables
# Authority: CC (Claude Code) executing GG directive
# ============================================================================

variable "gcp_project" {
  description = "GCP project ID for AiCan infrastructure"
  type        = string
}

variable "gcp_region" {
  description = "Primary GCP region for deployment"
  type        = string
  default     = "us-central1"
}

variable "environment" {
  description = "Deployment environment (dev, staging, prod)"
  type        = string
  default     = "dev"

  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "Environment must be dev, staging, or prod."
  }
}

variable "db_tier" {
  description = "Cloud SQL instance tier"
  type        = string
  default     = "db-f1-micro"  # Start small, scale as needed
}

variable "enable_deletion_protection" {
  description = "Enable deletion protection for Cloud SQL"
  type        = bool
  default     = true
}

variable "max_connections" {
  description = "Maximum database connections (Cloud Run limit: 100 per instance)"
  type        = number
  default     = 100
}

variable "vpc_connector_cidr" {
  description = "CIDR range for VPC Serverless Connector"
  type        = string
  default     = "10.8.0.0/28"
}
