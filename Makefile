.PHONY: dash-app test test-unit check lint format test-pipelines lint-pipelines test-audits lint-audits audit-gcs audit-gcs-deep terraform-check sync-github-vars

# Run the Dash app
dash-app:
	uv run --project dash_app --env-file .env dash-app

# Run all dash_app tests; BigQuery integration tests are skipped by default
test:
	uv run --project dash_app pytest dash_app/tests

# Run unit tests only; no credentials or network required
test-unit:
	uv run --project dash_app pytest dash_app/tests/unit

# Check BigQuery connectivity and the home summary
check:
	uv run --project dash_app --env-file .env python -m dash_app.data.check

# Run lint and formatting checks
lint:
	uv run --project dash_app ruff check dash_app
	uv run --project dash_app ruff format --check dash_app

# Apply formatting changes
format:
	uv run --project dash_app ruff format dash_app

# Run pipelines tests; no network required
test-pipelines:
	uv run --project pipelines pytest pipelines/tests

# Run pipelines lint and formatting checks
lint-pipelines:
	uv run --project pipelines ruff check pipelines
	uv run --project pipelines ruff format --check pipelines

# Check Terraform formatting and configuration validity
terraform-check:
	git ls-files "*.tf" | xargs -r terraform fmt -check
	tmp=$$(mktemp -d); TF_DATA_DIR=$$tmp terraform -chdir=infra/terraform/bootstrap init -backend=false >/dev/null; TF_DATA_DIR=$$tmp terraform -chdir=infra/terraform/bootstrap validate; rm -rf $$tmp
	tmp=$$(mktemp -d); TF_DATA_DIR=$$tmp terraform -chdir=infra/terraform init -backend=false >/dev/null; TF_DATA_DIR=$$tmp terraform -chdir=infra/terraform validate; rm -rf $$tmp

# Run audits tests; no network required
test-audits:
	uv run --project audits pytest audits/tests

# Run audits lint and formatting checks
lint-audits:
	uv run --project audits ruff check audits
	uv run --project audits ruff format --check audits

# Run a quick GCS audit
audit-gcs:
	uv run --project audits audits gcs

# Run a deep GCS audit
audit-gcs-deep:
	uv run --project audits audits gcs --deep

# Sync GitHub Actions repository variables from Terraform outputs
sync-github-vars:
	infra/terraform/scripts/sync-github-variables.sh
