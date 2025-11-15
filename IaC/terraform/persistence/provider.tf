# ============================================================================
# H62 Persistence Layer - Provider Configuration
# Authority: CC (Claude Code) executing GG directive
# Purpose: Production-grade GCP provider setup with remote state
# ============================================================================

terraform {
  required_version = ">= 1.6"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
    google-beta = {
      source  = "hashicorp/google-beta"
      version = "~> 5.0"
    }
  }

  # Remote state backend - UPDATE FOR YOUR ENVIRONMENT
  backend "gcs" {
    bucket = "aican-terraform-state"
    prefix = "persistence/state"
  }
}

provider "google" {
  project = var.gcp_project
  region  = var.gcp_region
}

provider "google-beta" {
  project = var.gcp_project
  region  = var.gcp_region
}
