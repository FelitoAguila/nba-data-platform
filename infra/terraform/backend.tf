terraform {
  backend "gcs" {
    prefix = "nba-platform/state"
  }
}
