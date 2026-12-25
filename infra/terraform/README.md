# Unified Terraform Blueprint (`infra/terraform/`)

Declarative Google Cloud foundation provisioning the **5 least-privilege IAM Service Accounts**, isolated **Cloud Storage buckets**, **BigQuery datasets**, **Firestore Native DB**, **Pub/Sub CDC event spine**, and optional **Cloud Spanner Enterprise** instance across all three planes.

## Progressive Deployment Tiers

| Tier | Enabled Flags | Monthly Idle Cost | Use Case |
| :--- | :--- | :--- | :--- |
| **Tier 0 (Local)** | None (run locally) | `$0` | DuckDB + SQLite + local FastAPI/OpenCLIP verification |
| **Tier 1 (Serverless)** | `enable_b2c_shop=true`, `enable_recsys=true` | `$0` (pay-per-use) | B2C Shopping Agent + RecSys API on Cloud Run (`min-instances=0`) |
| **Tier 2 (+ B2E Finance)** | Tier 1 + `enable_b2e_finance=true` | Low (storage/query) | Adds BigQuery `mart`/`agents` and read-only Finance A2A agent |
| **Tier 3 (Full Enterprise)** | All 4 flags `true` | Spanner 100 PU+ | Adds Supply-Chain Spanner Graph + FGAC Proposer/Executor HITL |

## Environment & API Prerequisites

- **Project Isolation**: This blueprint assumes **one Google Cloud project per environment** (`dev` vs `prod`), so BigQuery datasets (`guoglestore_mart`, `AGENTS`), Firestore DB (`gougle-shop`), and service accounts keep canonical IDs while globally unique GCS buckets and Pub/Sub topics carry `-${var.environment}`.
- **Required GCP APIs**: Enable `aiplatform.googleapis.com`, `bigquery.googleapis.com`, `firestore.googleapis.com`, `pubsub.googleapis.com`, `run.googleapis.com`, `secretmanager.googleapis.com`, `storage.googleapis.com`, and (for Tier 3) `spanner.googleapis.com` before running `terraform apply`.

## Usage

```bash
cd infra/terraform
cp environments/tier1-serverless.tfvars.example dev.tfvars
# Edit dev.tfvars with your real project_id
terraform init
terraform plan -var-file=dev.tfvars
```

App-level Cloud Run deployments and schema migrations remain owned by each plane repository (`gougle-store`, `gougle-shop`, `gougle-style`) to preserve independent release cycles.
