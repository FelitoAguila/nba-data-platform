resource "google_monitoring_notification_channel" "email" {
  project      = var.project_id
  display_name = "NBA Analytics pipeline alerts"
  type         = "email"
  labels = {
    email_address = var.alert_email
  }
}

resource "google_monitoring_alert_policy" "job_failure" {
  for_each = local.cloud_run_jobs

  project      = var.project_id
  display_name = "[NBA] Cloud Run job failed: ${each.key}"
  combiner     = "OR"
  severity     = "ERROR"

  conditions {
    display_name = "Failed execution count is greater than zero"

    condition_threshold {
      filter = join(" AND ", [
        "resource.type=\"cloud_run_job\"",
        "metric.type=\"run.googleapis.com/job/completed_execution_count\"",
        "resource.labels.job_name=\"${each.value}\"",
        "metric.labels.result=\"failed\"",
      ])
      comparison      = "COMPARISON_GT"
      threshold_value = 0
      duration        = "0s"

      aggregations {
        alignment_period   = "60s"
        per_series_aligner = "ALIGN_DELTA"
      }

      trigger {
        count = 1
      }
    }
  }

  alert_strategy {
    auto_close = "604800s"
  }

  notification_channels = [google_monitoring_notification_channel.email.name]

  documentation {
    content   = "Cloud Run job ${each.value} recorded a failed execution. Check Cloud Run job history and Cloud Logging for details."
    mime_type = "text/markdown"
  }
}
