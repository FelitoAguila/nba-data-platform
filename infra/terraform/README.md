# Terraform Infrastructure

Terraform configuration for the NBA Analytics platform's GCS data bucket, Cloud Run
runtime, scheduler, alerts, and GitHub Actions deployment identity.

This directory is split into two configurations:

```text
infra/terraform/bootstrap/   # state bucket + required GCP APIs
infra/terraform/             # data bucket, service accounts, runtime, IAM, alerts
```

The split exists because Terraform cannot store its state in a bucket that does not exist
yet.

---

## What Terraform manages

Bootstrap:

- required GCP project APIs;
- protected GCS bucket used for Terraform state.

Main:

- private GCS data bucket and lifecycle rules;
- pipeline ingestion service account;
- read-only audit service account;
- GitHub Actions deployer service account;
- Cloud Scheduler invoker service account;
- bucket IAM and operator impersonation permissions;
- Artifact Registry Docker repository and cleanup policies;
- Cloud Run Job for current-season ingestion;
- Cloud Run Job for quick audits;
- Cloud Scheduler jobs for both workloads;
- Workload Identity Federation for GitHub Actions;
- Cloud Monitoring email channel and job failure alerts;
- manifest retention lifecycle.

It does not create service-account JSON keys.

---

## Prerequisites

- Terraform >= 1.9
- Google Cloud SDK (`gcloud`)
- Docker for local image testing
- A GCP project with permission to enable APIs, create buckets, service accounts, Cloud
  Run jobs, Cloud Scheduler jobs, Artifact Registry repositories, and IAM bindings
- Application Default Credentials for Terraform

Authenticate Terraform with your user account:

```bash
gcloud auth application-default login
```

Important: Terraform must use your user ADC, not the pipeline or audit service account.
Those runtime accounts cannot read the Terraform state bucket.

---

## 1. Bootstrap Terraform state and APIs

```bash
cd infra/terraform/bootstrap
cp terraform.tfvars.example terraform.tfvars
```

Edit `terraform.tfvars`:

```hcl
project_id        = "your-gcp-project-id"
region            = "us-central1"
state_bucket_name = "your-globally-unique-terraform-state-bucket"
```

Apply:

```bash
terraform init
terraform fmt -check
terraform validate
terraform plan
terraform apply
```

The bootstrap state stays local and is gitignored. The state bucket it creates is
protected with `prevent_destroy = true` and versioning enabled.

The bootstrap also enables the APIs needed by the runtime:

- Storage
- IAM
- IAM Credentials
- Security Token Service
- Artifact Registry
- Cloud Run
- Cloud Scheduler
- Cloud Monitoring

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
audit_service_account_id  = "nba-audits-reader"
operator_principal        = "user:you@example.com"
quarantine_retention_days = 30
alert_email               = "you@example.com"
scheduler_paused          = true
```

`operator_principal` must use an IAM principal format such as `user:...` or
`group:...`.

`alert_email` receives Cloud Monitoring failure alerts. The email channel must be verified
after creation.

`scheduler_paused = true` is intentional for the first apply. It prevents placeholder
images from running before the first CD deployment.

Initialize with the remote backend:

```bash
terraform init -backend-config=backend.hcl
terraform fmt -check
terraform validate
terraform plan
terraform apply
```

After this apply, the Cloud Run Jobs exist but still use placeholder images, and both
Cloud Scheduler jobs are paused.

---

## 3. Configure GitHub Actions repository variables

The CD workflow uses repository variables, not secrets. From `infra/terraform`, read the
outputs:

```bash
terraform output
```

Set these GitHub Actions repository variables:

| GitHub variable | Terraform source |
|---|---|
| `GCP_PROJECT_ID` | `project_id` in tfvars |
| `GCP_REGION` | `region` in tfvars |
| `ARTIFACT_REGISTRY_REPOSITORY` | `artifact_registry_repository` |
| `PIPELINE_JOB_NAME` | `pipeline_job_name` |
| `AUDIT_JOB_NAME` | `audit_job_name` |
| `GCP_WORKLOAD_IDENTITY_PROVIDER` | `workload_identity_provider` |
| `GCP_DEPLOYER_SERVICE_ACCOUNT` | `deployer_service_account_email` |

### Sync variables with the repository script

The normal path is the checked-in script:

```bash
make sync-github-vars
```

Review without changing GitHub first:

```bash
infra/terraform/scripts/sync-github-variables.sh --dry-run
```

The script:

- reads values from `terraform output`;
- targets the repository from the `github_repository` Terraform output;
- creates or updates all seven GitHub repository variables;
- verifies the result with `gh variable list`.

Prerequisites:

- Terraform state is readable with your user ADC;
- `gh` is installed and authenticated (`gh auth login`);
- Terraform outputs include `project_id`, `region`, and `github_repository`.

If those outputs were added after an earlier apply, run `terraform apply` once to record
them before using the script.

### Manual fallback

```bash
gh variable set GCP_PROJECT_ID --body "your-gcp-project-id"
gh variable set GCP_REGION --body "us-central1"
gh variable set ARTIFACT_REGISTRY_REPOSITORY \
  --body "$(terraform output -raw artifact_registry_repository)"
gh variable set PIPELINE_JOB_NAME \
  --body "$(terraform output -raw pipeline_job_name)"
gh variable set AUDIT_JOB_NAME \
  --body "$(terraform output -raw audit_job_name)"
gh variable set GCP_WORKLOAD_IDENTITY_PROVIDER \
  --body "$(terraform output -raw workload_identity_provider)"
gh variable set GCP_DEPLOYER_SERVICE_ACCOUNT \
  --body "$(terraform output -raw deployer_service_account_email)"
```

The CD workflow is [`.github/workflows/deploy.yml`](../../.github/workflows/deploy.yml).
It runs after CI succeeds on `main`, or manually through `workflow_dispatch`.

It does not run Terraform. It:

1. authenticates with Workload Identity Federation;
2. builds both container images;
3. pushes them to Artifact Registry tagged with the Git SHA;
4. updates both Cloud Run Jobs.

---

## 4. First image deployment

Run the CD workflow manually once:

```bash
gh workflow run deploy.yml
gh run watch
```

Or use the GitHub Actions UI: **Actions → Deploy → Run workflow**.

Verify that both jobs were updated:

```bash
gcloud run jobs describe "$(terraform output -raw pipeline_job_name)" \
  --region us-central1 \
  --format='value(template.template.containers[0].image)'

gcloud run jobs describe "$(terraform output -raw audit_job_name)" \
  --region us-central1 \
  --format='value(template.template.containers[0].image)'
```

---

## 5. Unpause the schedules

After the real images are deployed, set:

```hcl
scheduler_paused = false
```

and apply again:

```bash
terraform plan
terraform apply
```

The ingestion job then runs daily at `11:00 UTC`; the quick audit runs daily at
`12:00 UTC`.

---

## Runtime layout

```text
Cloud Scheduler
    ├── 11:00 UTC → Cloud Run Job: nba-pipelines-ingest
    └── 12:00 UTC → Cloud Run Job: nba-audits-quick

Cloud Run Jobs
    ├── ingestion → GCS landing/raw/manifests
    └── audits    → read-only GCS validation
```

Both jobs run in `us-central1`.

### Pipeline job

- image: `<artifact-registry>/pipelines:<git-sha>`;
- service account: `nba-pipelines-ingest`;
- command: `pipelines ingest all --season current`;
- GCS bucket/project/prefix configured as environment variables;
- 1 vCPU / 512 MiB / 30-minute timeout / 1 retry by default.

### Audit job

- image: `<artifact-registry>/audits:<git-sha>`;
- service account: `nba-audits-reader`;
- command: `audits gcs`;
- read-only bucket access;
- 1 vCPU / 512 MiB / 30-minute timeout / 1 retry by default.

Terraform ignores Cloud Run Job image fields. GitHub Actions owns image updates.

---

## Artifact Registry

Terraform creates one Docker repository for both images.

Cleanup policies:

- keep the last 5 tagged versions;
- delete tagged versions older than 30 days;
- delete untagged versions older than 7 days.

Override with:

```hcl
artifact_retention_count = 5
artifact_retention_days  = 30
```

Image tags use the Git SHA, so they are immutable references.

---

## Alerts

Terraform creates an email notification channel and failure alert policies for both jobs.

The alert fires when:

```text
run.googleapis.com/job/completed_execution_count{result="failed"}
```

is greater than zero. Because this metric is DELTA, the threshold condition aligns it
with `ALIGN_DELTA` over a 60-second window.

After Terraform creates the channel, verify the email address from the Cloud Monitoring
verification email. Until verified, alert delivery may not work.

---

## Manifest retention

The data bucket deletes `manifests/` objects after 365 days by default.

Override with:

```hcl
manifest_retention_days = 365
```

---

## Manual execution

Run the ingestion job:

```bash
gcloud run jobs execute "$(terraform output -raw pipeline_job_name)" \
  --region us-central1 \
  --wait
```

Run the quick audit:

```bash
gcloud run jobs execute "$(terraform output -raw audit_job_name)" \
  --region us-central1 \
  --wait
```

Check recent executions:

```bash
gcloud run jobs executions list \
  --job "$(terraform output -raw pipeline_job_name)" \
  --region us-central1 \
  --limit 5
```

---

## Rollback

To roll back to a previous image tag, update the job directly:

```bash
gcloud run jobs update "$(terraform output -raw pipeline_job_name)" \
  --region us-central1 \
  --image "us-central1-docker.pkg.dev/PROJECT/nba-platform/pipelines:PREVIOUS_SHA"
```

Because Terraform ignores image changes, this manual rollback remains in effect until the
next CD deployment.

---

## Authentication and identity

Terraform apply:

```bash
gcloud auth application-default login
```

Pipeline runs or manual tests:

```bash
PIPELINE_SA="$(terraform output -raw service_account_email)"
gcloud auth application-default login \
  --impersonate-service-account="$PIPELINE_SA"
```

Audit runs:

```bash
AUDIT_SA="$(terraform output -raw audit_service_account_email)"
gcloud auth application-default login \
  --impersonate-service-account="$AUDIT_SA"
```

GitHub Actions:

- authenticates without keys through Workload Identity Federation;
- is restricted to this repository and `refs/heads/main`;
- impersonates `nba-github-deployer`;
- can push images and update jobs, but cannot run Terraform.

Do not grant the pipeline or audit service accounts access to Terraform state.

---

## Useful commands

```bash
# Format and validate (uses temporary Terraform data dirs)
make terraform-check

# Review changes
terraform plan

# Inspect state
terraform state list

# Show outputs
terraform output

# Show image repositories
terraform output -raw pipeline_image_repository
terraform output -raw audit_image_repository
```

---

## Troubleshooting

### Terraform gives 403 reading state

Terraform is using the pipeline service account ADC.

```bash
gcloud auth application-default login
```

Then rerun Terraform as your user.

### `terraform init -backend=false` tries to open state locally

Use:

```bash
make terraform-check
```

The Make target initializes each configuration with a temporary `TF_DATA_DIR`.

### `sync-github-variables.sh` fails

- `could not read Terraform output`: ADC is not your user account, or Terraform was not
  applied after the new outputs were added.
- `gh is not authenticated`: run `gh auth login`.
- Unknown repository: check the `github_repository` Terraform output matches the target
  GitHub repository.

### CD workflow cannot authenticate

Check:

- `GCP_WORKLOAD_IDENTITY_PROVIDER` is the full provider resource name;
- `GCP_DEPLOYER_SERVICE_ACCOUNT` is the deployer email;
- the CD run is from `main`;
- the repository matches `FelitoAguila/nba-data-platform`.

### CD cannot update a Cloud Run Job

Confirm the Terraform apply created both jobs and granted:

- Artifact Registry writer on the repository;
- Cloud Run job update permissions;
- service-account actAs permissions.

### Cloud Scheduler returns 401

The Run Admin API expects an OAuth token. Terraform uses `oauth_token`, not `oidc_token`.
Confirm the scheduler service account has `roles/run.invoker` on each job.

### Alerts do not arrive

Verify the Cloud Monitoring email channel. Check Cloud Monitoring notification channel
status and the alert policy history.

### Pipeline job runs with the hello image

The first Terraform apply uses placeholders until CD deploys real images. Run the CD
workflow, then confirm the job image and unpause schedules.
