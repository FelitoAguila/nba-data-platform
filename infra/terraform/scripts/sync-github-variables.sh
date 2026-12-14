#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage: sync-github-variables.sh [--dry-run]

Reads deployed infrastructure values from Terraform outputs and creates or updates the
GitHub Actions repository variables required by the Deploy workflow.

Options:
  --dry-run   Print the variables without changing GitHub.
  -h, --help  Show this help.

Prerequisites:
  - Terraform outputs are available and readable with your user ADC.
  - GitHub CLI (`gh`) is installed and authenticated for the target repository.
USAGE
}

dry_run=false
for arg in "$@"; do
  case "$arg" in
    --dry-run)
      dry_run=true
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Error: unknown argument: $arg" >&2
      usage >&2
      exit 2
      ;;
  esac
done

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
terraform_dir="$(cd "$script_dir/.." && pwd)"

if ! command -v terraform >/dev/null 2>&1; then
  echo "Error: terraform is required." >&2
  exit 1
fi

if [[ "$dry_run" != true ]]; then
  if ! command -v gh >/dev/null 2>&1; then
    echo "Error: GitHub CLI (gh) is required." >&2
    exit 1
  fi
  if ! gh auth status >/dev/null 2>&1; then
    echo "Error: gh is not authenticated. Run: gh auth login" >&2
    exit 1
  fi
fi

tf_output() {
  local name="$1"
  local value
  if ! value="$(terraform -chdir="$terraform_dir" output -raw "$name")"; then
    echo "Error: could not read Terraform output '$name'." >&2
    echo "Run terraform apply in infra/terraform using your user ADC, then try again." >&2
    exit 1
  fi
  if [[ -z "$value" ]]; then
    echo "Error: Terraform output '$name' is empty." >&2
    exit 1
  fi
  printf '%s' "$value"
}

repository="$(tf_output github_repository)"

set_variable() {
  local name="$1"
  local value="$2"

  if [[ "$dry_run" == true ]]; then
    printf '[dry-run] %s=%s\n' "$name" "$value"
    return
  fi

  gh variable set "$name" --repo "$repository" --body "$value"
  printf 'set %s\n' "$name"
}

echo "GitHub repository: $repository"

set_variable GCP_PROJECT_ID "$(tf_output project_id)"
set_variable GCP_REGION "$(tf_output region)"
set_variable ARTIFACT_REGISTRY_REPOSITORY "$(tf_output artifact_registry_repository)"
set_variable PIPELINE_JOB_NAME "$(tf_output pipeline_job_name)"
set_variable AUDIT_JOB_NAME "$(tf_output audit_job_name)"
set_variable GCP_WORKLOAD_IDENTITY_PROVIDER "$(tf_output workload_identity_provider)"
set_variable GCP_DEPLOYER_SERVICE_ACCOUNT "$(tf_output deployer_service_account_email)"

if [[ "$dry_run" != true ]]; then
  echo "Verifying repository variables:"
  gh variable list --repo "$repository"
fi
