locals {
  labels = {
    application = "nba-analytics"
    component   = "pipelines"
    managed_by  = "terraform"
  }
}

resource "google_service_account" "ingest" {
  project      = var.project_id
  account_id   = var.service_account_id
  display_name = "NBA pipelines ingestion"
}

resource "google_service_account" "audit" {
  project      = var.project_id
  account_id   = var.audit_service_account_id
  display_name = "NBA audits reader"
}

resource "google_storage_bucket" "data" {
  name                        = var.bucket_name
  location                    = var.region
  storage_class               = "STANDARD"
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  labels                      = local.labels

  lifecycle_rule {
    condition {
      age            = var.quarantine_retention_days
      matches_prefix = ["quarantine/"]
    }
    action {
      type = "Delete"
    }
  }

  lifecycle_rule {
    condition {
      age = 1
    }
    action {
      type = "AbortIncompleteMultipartUpload"
    }
  }
}

resource "google_storage_bucket_iam_member" "ingest_object_admin" {
  bucket = google_storage_bucket.data.name
  role   = "roles/storage.objectAdmin"
  member = "serviceAccount:${google_service_account.ingest.email}"
}

resource "google_storage_bucket_iam_member" "audit_object_viewer" {
  bucket = google_storage_bucket.data.name
  role   = "roles/storage.objectViewer"
  member = "serviceAccount:${google_service_account.audit.email}"
}

resource "google_service_account_iam_member" "operator_token_creator" {
  count = var.operator_principal == null ? 0 : 1

  service_account_id = google_service_account.ingest.name
  role               = "roles/iam.serviceAccountTokenCreator"
  member             = var.operator_principal
}

resource "google_service_account_iam_member" "operator_audit_token_creator" {
  count = var.operator_principal == null ? 0 : 1

  service_account_id = google_service_account.audit.name
  role               = "roles/iam.serviceAccountTokenCreator"
  member             = var.operator_principal
}
