.PHONY: dash-app test test-unit check lint format test-pipelines lint-pipelines terraform-check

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
	terraform fmt -check -recursive infra/terraform
	cd infra/terraform/bootstrap && terraform init -backend=false && terraform validate
	cd infra/terraform && terraform init -backend=false && terraform validate
