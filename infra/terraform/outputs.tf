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
