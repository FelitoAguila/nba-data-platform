locals {
  cloud_run_jobs = {
    pipeline = google_cloud_run_v2_job.ingest.name
    audit    = google_cloud_run_v2_job.audit.name
  }
}

resource "google_cloud_run_v2_job" "ingest" {
  project             = var.project_id
  location            = var.region
  name                = var.pipeline_job_name
  labels              = local.labels
  deletion_protection = false

  template {
    task_count  = 1
    parallelism = 1

    template {
      service_account = google_service_account.ingest.email
      timeout         = "${var.cloud_run_timeout_seconds}s"
      max_retries     = var.cloud_run_max_retries

      containers {
        image = var.pipeline_image

        resources {
          limits = {
            cpu    = var.cloud_run_cpu
            memory = var.cloud_run_memory
          }
        }

        env {
          name  = "PIPELINES_STORAGE_BACKEND"
          value = "gcs"
        }

        env {
          name  = "PIPELINES_GCS_BUCKET"
          value = google_storage_bucket.data.name
        }

        env {
          name  = "PIPELINES_GCS_PROJECT"
          value = var.project_id
        }

        env {
          name  = "PIPELINES_GCS_PREFIX"
          value = ""
        }

        env {
          name  = "PIPELINES_LOG_LEVEL"
          value = "INFO"
        }
      }
    }
  }

  lifecycle {
    ignore_changes = [template[0].template[0].containers[0].image]
  }
}

resource "google_cloud_run_v2_job" "audit" {
  project             = var.project_id
  location            = var.region
  name                = var.audit_job_name
  labels              = local.labels
  deletion_protection = false

  template {
    task_count  = 1
    parallelism = 1

    template {
      service_account = google_service_account.audit.email
      timeout         = "${var.cloud_run_timeout_seconds}s"
      max_retries     = var.cloud_run_max_retries

      containers {
        image = var.audit_image

        resources {
          limits = {
            cpu    = var.cloud_run_cpu
            memory = var.cloud_run_memory
          }
        }

        env {
          name  = "AUDITS_GCS_BUCKET"
          value = google_storage_bucket.data.name
        }

        env {
          name  = "AUDITS_GCS_PROJECT"
          value = var.project_id
        }

        env {
          name  = "AUDITS_GCS_PREFIX"
          value = ""
        }

        env {
          name  = "AUDITS_LOG_LEVEL"
          value = "INFO"
        }
      }
    }
  }

  lifecycle {
    ignore_changes = [template[0].template[0].containers[0].image]
  }
}

resource "google_cloud_run_v2_job_iam_member" "deployer_update" {
  for_each = local.cloud_run_jobs

  project  = var.project_id
  location = var.region
  name     = each.value
  role     = "roles/run.developer"
  member   = "serviceAccount:${google_service_account.deployer.email}"
}

resource "google_cloud_run_v2_job_iam_member" "scheduler_invoker" {
  for_each = local.cloud_run_jobs

  project  = var.project_id
  location = var.region
  name     = each.value
  role     = "roles/run.invoker"
  member   = "serviceAccount:${google_service_account.scheduler.email}"
}
