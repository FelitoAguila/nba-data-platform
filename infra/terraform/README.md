# Terraform Infrastructure

Terraform configuration for the NBA Analytics platform's GCS data bucket and pipeline
identity.

This directory is intentionally split into two configurations:

```text
infra/terraform/bootstrap/   # creates the GCS bucket used for Terraform state
infra/terraform/             # creates the data bucket, service account, and IAM
```

The split exists because Terraform cannot store its state in a bucket that does not exist
yet.

---

## What Terraform manages

The bootstrap configuration manages:

- required GCP project APIs;
- the protected GCS bucket used for Terraform state.

The main configuration manages:

- one private GCS bucket for pipeline data;
- one dedicated pipeline ingestion service account;
- bucket IAM for that service account;
- optional permission for a human operator to impersonate the service account;
- quarantine lifecycle rules.

It does not create service-account JSON keys.

---

## Prerequisites

- Terraform >= 1.9
- Google Cloud SDK (`gcloud`)
- A GCP project with permission to enable APIs, create buckets, create service accounts,
  and manage IAM
- Application Default Credentials for Terraform

Authenticate once:

```bash
gcloud auth application-default login
```

Terraform reads your ADC automatically.

---

## 1. Bootstrap Terraform state

Run from the repository root:

```bash
cd infra/terraform/bootstrap
cp terraform.tfvars.example terraform.tfvars
```

Edit `terraform.tfvars` and provide:

```hcl
project_id        = "your-gcp-project-id"
region            = "us-central1"
state_bucket_name = "your-globally-unique-terraform-state-bucket"
```

Then initialize and apply:

```bash
terraform init
terraform fmt
terraform validate
terraform plan
terraform apply
```

The bootstrap state stays local and is gitignored. The state bucket it creates is
protected with `prevent_destroy = true` and versioning enabled.

Note the output:

```bash
terraform output state_bucket_name
```

---

## 2. Configure the main Terraform backend

From `infra/terraform`:

```bash
cp backend.hcl.example backend.hcl
```

Edit `backend.hcl`:

```hcl
bucket = "your-terraform-state-bucket-from-bootstrap"
```

Create the main variables file:

```bash
cp terraform.tfvars.example terraform.tfvars
```

Fill in:

```hcl
project_id                = "your-gcp-project-id"
region                    = "us-central1"
bucket_name               = "your-globally-unique-nba-data-bucket"
service_account_id        = "nba-pipelines-ingest"
operator_principal        = "user:you@example.com"
quarantine_retention_days = 30
```

`operator_principal` must use an IAM principal format such as `user:...` or
`group:...`. Leave it as `null` if impersonation permission should not be granted.

Initialize with the remote backend:

```bash
terraform init -backend-config=backend.hcl
terraform fmt
terraform validate
terraform plan
terraform apply
```

---

## 3. Configure the pipeline for GCS

After apply, read the outputs:

```bash
terraform output bucket_name
terraform output service_account_email
```

Configure Application Default Credentials to impersonate the pipeline service account:

```bash
gcloud auth application-default login \
  --impersonate-service-account="$(terraform output -raw service_account_email)"
```

Set the pipeline environment:

```bash
export PIPELINES_STORAGE_BACKEND=gcs
export PIPELINES_GCS_BUCKET="$(terraform output -raw bucket_name)"
export PIPELINES_GCS_PROJECT="your-gcp-project-id"
export PIPELINES_GCS_PREFIX="dev"   # optional
```

Then run from the repository root:

```bash
uv run --project pipelines pipelines ingest all --season 2026-27
```

---

## GCS layout

The data bucket mirrors the local layout:

```text
gs://<bucket>/<prefix>/
├── landing/nba_api/...
├── raw/nba_api/...
├── manifests/<run_id>.json
└── quarantine/<run_id>/...
```

Data bucket settings:

- uniform bucket-level access: enabled;
- public access prevention: enforced;
- object versioning: disabled;
- quarantine objects deleted after `quarantine_retention_days`;
- incomplete multipart uploads aborted after one day.

---

## Useful commands

```bash
# Format and validate
terraform fmt -recursive
terraform validate

# Review changes
terraform plan
terraform plan -out=tfplan
terraform apply tfplan

# Inspect managed resources
terraform state list

# Show outputs
terraform output
```

---

## Security notes

- Do not commit `terraform.tfstate`, `*.tfplan`, `terraform.tfvars`, or `backend.hcl`.
- Commit `.terraform.lock.hcl`.
- Do not create or commit service-account keys.
- The state bucket is protected by `prevent_destroy`.
- Terraform apply should be a reviewed manual action, not automatic CI.
- CI only checks formatting and configuration validity.

---

## Troubleshooting

### `terraform init` cannot find the backend bucket

The bootstrap configuration has not been applied yet, or `backend.hcl` points to the
wrong bucket.

### Permission denied while enabling APIs

The authenticated user needs permission to enable project services. You may need
`roles/serviceusage.serviceUsageAdmin` or equivalent.

### Pipeline cannot upload to GCS

Check:

- `PIPELINES_STORAGE_BACKEND=gcs`;
- `PIPELINES_GCS_BUCKET`;
- ADC impersonation is active;
- the service account has `roles/storage.objectAdmin` on the data bucket.

### Impersonation fails

Confirm that `operator_principal` matches the active user and that the main Terraform
configuration was applied after setting it.
