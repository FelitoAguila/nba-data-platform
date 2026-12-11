resource "google_cloud_scheduler_job" "ingest" {
  project          = var.project_id
  region           = var.region
  name             = var.pipeline_scheduler_name
  description      = "Daily NBA current-season ingestion"
  schedule         = var.ingestion_schedule
  time_zone        = var.scheduler_time_zone
  attempt_deadline = "180s"
  paused           = var.scheduler_paused

  http_target {
    http_method = "POST"
    uri         = "https://run.googleapis.com/v2/projects/${var.project_id}/locations/${var.region}/jobs/${google_cloud_run_v2_job.ingest.name}:run"
    body        = base64encode("{}")

    oauth_token {
      service_account_email = google_service_account.scheduler.email
      scope                 = "https://www.googleapis.com/auth/cloud-platform"
    }
  }

  retry_config {
    retry_count = 0
  }

  depends_on = [google_cloud_run_v2_job_iam_member.scheduler_invoker]
}

resource "google_cloud_scheduler_job" "audit" {
  project          = var.project_id
  region           = var.region
  name             = var.audit_scheduler_name
  description      = "Daily quick GCS dataset audit"
  schedule         = var.audit_schedule
  time_zone        = var.scheduler_time_zone
  attempt_deadline = "180s"
  paused           = var.scheduler_paused

  http_target {
    http_method = "POST"
    uri         = "https://run.googleapis.com/v2/projects/${var.project_id}/locations/${var.region}/jobs/${google_cloud_run_v2_job.audit.name}:run"
    body        = base64encode("{}")

    oauth_token {
      service_account_email = google_service_account.scheduler.email
      scope                 = "https://www.googleapis.com/auth/cloud-platform"
    }
  }

  retry_config {
    retry_count = 0
  }

  depends_on = [google_cloud_run_v2_job_iam_member.scheduler_invoker]
}
