output "bucket_name" {
  description = "GCS data bucket name."
  value       = google_storage_bucket.data.name
}

output "bucket_uri" {
  description = "GCS URI for the data bucket."
  value       = "gs://${google_storage_bucket.data.name}"
}

output "service_account_email" {
  description = "Email of the dedicated pipeline ingestion service account."
  value       = google_service_account.ingest.email
}

output "service_account_name" {
  description = "Fully qualified name of the pipeline ingestion service account."
  value       = google_service_account.ingest.name
}

output "audit_service_account_email" {
  description = "Email of the read-only audit service account."
  value       = google_service_account.audit.email
}

output "audit_service_account_name" {
  description = "Fully qualified name of the read-only audit service account."
  value       = google_service_account.audit.name
}

output "artifact_registry_repository" {
  description = "Artifact Registry repository name."
  value       = google_artifact_registry_repository.images.repository_id
}

output "artifact_registry_repository_url" {
  description = "Base URL for the Artifact Registry Docker repository."
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.images.repository_id}"
}

output "pipeline_job_name" {
  description = "Cloud Run Job name for ingestion."
  value       = google_cloud_run_v2_job.ingest.name
}

output "audit_job_name" {
  description = "Cloud Run Job name for audits."
  value       = google_cloud_run_v2_job.audit.name
}

output "pipeline_scheduler_name" {
  description = "Cloud Scheduler job name for ingestion."
  value       = google_cloud_scheduler_job.ingest.name
}

output "audit_scheduler_name" {
  description = "Cloud Scheduler job name for audits."
  value       = google_cloud_scheduler_job.audit.name
}

output "deployer_service_account_email" {
  description = "Email of the GitHub Actions deployer service account."
  value       = google_service_account.deployer.email
}

output "scheduler_service_account_email" {
  description = "Email of the Cloud Scheduler invoker service account."
  value       = google_service_account.scheduler.email
}

output "workload_identity_provider" {
  description = "Full Workload Identity Provider resource name for GitHub Actions."
  value       = google_iam_workload_identity_pool_provider.github.name
}

output "alert_notification_channel" {
  description = "Cloud Monitoring notification channel name."
  value       = google_monitoring_notification_channel.email.name
}

output "pipeline_image_repository" {
  description = "Artifact Registry image path prefix for the pipeline image."
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.images.repository_id}/pipelines"
}

output "audit_image_repository" {
  description = "Artifact Registry image path prefix for the audit image."
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.images.repository_id}/audits"
}

output "project_id" {
  description = "GCP project ID."
  value       = var.project_id
}

output "region" {
  description = "GCP region."
  value       = var.region
}

output "github_repository" {
  description = "GitHub repository allowed to deploy through Workload Identity Federation."
  value       = var.github_repository
}
