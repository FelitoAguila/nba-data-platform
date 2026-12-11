variable "project_id" {
  description = "GCP project ID that owns the pipeline resources."
  type        = string
}

variable "region" {
  description = "GCP region for the data bucket."
  type        = string
  default     = "us-central1"
}

variable "bucket_name" {
  description = "Globally unique GCS bucket name for raw and landing data."
  type        = string
}

variable "service_account_id" {
  description = "Account ID for the dedicated pipeline ingestion service account."
  type        = string
  default     = "nba-pipelines-ingest"

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{4,28}[a-z0-9]$", var.service_account_id))
    error_message = "service_account_id must be 6-30 lowercase letters, digits, or hyphens."
  }
}

variable "audit_service_account_id" {
  description = "Account ID for the read-only audit service account."
  type        = string
  default     = "nba-audits-reader"

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{4,28}[a-z0-9]$", var.audit_service_account_id))
    error_message = "audit_service_account_id must be 6-30 lowercase letters, digits, or hyphens."
  }
}

variable "operator_principal" {
  description = "Optional IAM principal allowed to impersonate the pipeline service account, e.g. user:you@example.com."
  type        = string
  default     = null
}

variable "quarantine_retention_days" {
  description = "Number of days to retain failed-payload quarantine objects."
  type        = number
  default     = 30

  validation {
    condition     = var.quarantine_retention_days >= 1
    error_message = "quarantine_retention_days must be at least 1."
  }
}
