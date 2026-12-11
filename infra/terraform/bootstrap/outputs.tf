output "state_bucket_name" {
  description = "GCS bucket that stores the main Terraform state."
  value       = google_storage_bucket.state.name
}

output "state_bucket_uri" {
  description = "GCS URI for the Terraform state bucket."
  value       = "gs://${google_storage_bucket.state.name}"
}
