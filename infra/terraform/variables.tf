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

variable "deployer_service_account_id" {
  description = "Account ID for the GitHub Actions deployer service account."
  type        = string
  default     = "nba-github-deployer"

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{4,28}[a-z0-9]$", var.deployer_service_account_id))
    error_message = "deployer_service_account_id must be 6-30 lowercase letters, digits, or hyphens."
  }
}

variable "scheduler_service_account_id" {
  description = "Account ID for the Cloud Scheduler invoker service account."
  type        = string
  default     = "nba-scheduler-invoker"

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{4,28}[a-z0-9]$", var.scheduler_service_account_id))
    error_message = "scheduler_service_account_id must be 6-30 lowercase letters, digits, or hyphens."
  }
}

variable "artifact_registry_repository_id" {
  description = "Artifact Registry Docker repository ID."
  type        = string
  default     = "nba-platform"
}

variable "artifact_retention_count" {
  description = "Number of recent image versions to keep in Artifact Registry."
  type        = number
  default     = 5

  validation {
    condition     = var.artifact_retention_count >= 1
    error_message = "artifact_retention_count must be at least 1."
  }
}

variable "artifact_retention_days" {
  description = "Maximum age in days for tagged Artifact Registry image versions."
  type        = number
  default     = 30

  validation {
    condition     = var.artifact_retention_days >= 1
    error_message = "artifact_retention_days must be at least 1."
  }
}

variable "manifest_retention_days" {
  description = "Number of days to retain run manifests in GCS."
  type        = number
  default     = 365

  validation {
    condition     = var.manifest_retention_days >= 1
    error_message = "manifest_retention_days must be at least 1."
  }
}

variable "pipeline_job_name" {
  description = "Cloud Run Job name for current-season ingestion."
  type        = string
  default     = "nba-pipelines-ingest"
}

variable "audit_job_name" {
  description = "Cloud Run Job name for the quick GCS audit."
  type        = string
  default     = "nba-audits-quick"
}

variable "pipeline_scheduler_name" {
  description = "Cloud Scheduler job name for ingestion."
  type        = string
  default     = "nba-pipelines-daily"
}

variable "audit_scheduler_name" {
  description = "Cloud Scheduler job name for the quick audit."
  type        = string
  default     = "nba-audits-daily"
}

variable "pipeline_image" {
  description = "Pipeline container image. Placeholder is used until the first CD deployment."
  type        = string
  default     = "us-docker.pkg.dev/cloudrun/container/hello:latest"
}

variable "audit_image" {
  description = "Audit container image. Placeholder is used until the first CD deployment."
  type        = string
  default     = "us-docker.pkg.dev/cloudrun/container/hello:latest"
}

variable "scheduler_paused" {
  description = "Whether Cloud Scheduler jobs start paused. Set false after images are deployed."
  type        = bool
  default     = true
}

variable "ingestion_schedule" {
  description = "Cron schedule for daily ingestion."
  type        = string
  default     = "0 11 * * *"
}

variable "audit_schedule" {
  description = "Cron schedule for the daily quick audit."
  type        = string
  default     = "0 12 * * *"
}

variable "scheduler_time_zone" {
  description = "Time zone for Cloud Scheduler jobs."
  type        = string
  default     = "UTC"
}

variable "cloud_run_timeout_seconds" {
  description = "Timeout for each Cloud Run Job task."
  type        = number
  default     = 1800

  validation {
    condition     = var.cloud_run_timeout_seconds >= 1
    error_message = "cloud_run_timeout_seconds must be at least 1."
  }
}

variable "cloud_run_max_retries" {
  description = "Cloud Run Job task retry count."
  type        = number
  default     = 1

  validation {
    condition     = var.cloud_run_max_retries >= 0
    error_message = "cloud_run_max_retries must be >= 0."
  }
}

variable "cloud_run_cpu" {
  description = "CPU limit for Cloud Run Job containers."
  type        = string
  default     = "1"
}

variable "cloud_run_memory" {
  description = "Memory limit for Cloud Run Job containers."
  type        = string
  default     = "512Mi"
}

variable "alert_email" {
  description = "Email address for Cloud Monitoring failure alerts."
  type        = string
}

variable "github_repository" {
  description = "GitHub repository allowed to deploy via Workload Identity Federation."
  type        = string
  default     = "FelitoAguila/nba-data-platform"
}

variable "github_branch" {
  description = "GitHub branch allowed to deploy via Workload Identity Federation."
  type        = string
  default     = "main"
}

variable "workload_identity_pool_id" {
  description = "Workload Identity Pool ID for GitHub Actions."
  type        = string
  default     = "github-actions"
}

variable "workload_identity_provider_id" {
  description = "Workload Identity Pool provider ID for GitHub Actions."
  type        = string
  default     = "github"
}
