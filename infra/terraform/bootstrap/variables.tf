variable "project_id" {
  description = "GCP project ID that will own the Terraform state bucket."
  type        = string
}

variable "region" {
  description = "Default GCP region for the state bucket."
  type        = string
  default     = "us-central1"
}

variable "state_bucket_name" {
  description = "Globally unique GCS bucket name for Terraform remote state."
  type        = string
}
