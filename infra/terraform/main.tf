terraform {
  required_version = ">= 1.7.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

locals {
  common_labels = {
    platform    = "gougle-retail-ai"
    environment = var.environment
    managed_by  = "terraform"
  }
}

# --- Shared Event Spine (Pub/Sub CDC + DLQ for Stockout, Recall & Telemetry) ---

resource "google_pubsub_topic" "catalog_cdc" {
  name   = "gougle-catalog-cdc-${var.environment}"
  labels = local.common_labels
}

resource "google_pubsub_topic" "catalog_cdc_dlq" {
  name   = "gougle-catalog-cdc-dlq-${var.environment}"
  labels = local.common_labels
}

resource "google_pubsub_topic" "recsys_telemetry" {
  name   = "gougle-recsys-telemetry-${var.environment}"
  labels = local.common_labels
}

# --- Plane 1A: B2E Finance Analytics (Read-Only LoB) ---

resource "google_service_account" "b2e_finance" {
  count        = var.enable_b2e_finance ? 1 : 0
  account_id   = "guoglestore-finance-sa"
  display_name = "GougleStore B2E Finance Read-Only Agent SA"
}

resource "google_bigquery_dataset" "b2e_mart" {
  count         = var.enable_b2e_finance ? 1 : 0
  dataset_id    = "guoglestore_mart"
  location      = var.region
  friendly_name = "GougleStore B2E Revenue Mart"
  labels        = local.common_labels
}

resource "google_bigquery_dataset" "b2e_agents" {
  count         = var.enable_b2e_finance ? 1 : 0
  dataset_id    = "AGENTS"
  location      = var.region
  friendly_name = "GougleStore dbt AGENTS Semantic Catalog"
  labels        = local.common_labels
}

resource "google_storage_bucket" "b2e_okf" {
  count                       = var.enable_b2e_finance || var.enable_b2e_ops_spanner ? 1 : 0
  name                        = "${var.project_id}-b2e-okf-${var.environment}"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  labels                      = local.common_labels
}

resource "google_bigquery_dataset_iam_member" "finance_mart_viewer" {
  count      = var.enable_b2e_finance ? 1 : 0
  dataset_id = google_bigquery_dataset.b2e_mart[0].dataset_id
  role       = "roles/bigquery.dataViewer"
  member     = "serviceAccount:${google_service_account.b2e_finance[0].email}"
}

resource "google_bigquery_dataset_iam_member" "finance_agents_viewer" {
  count      = var.enable_b2e_finance ? 1 : 0
  dataset_id = google_bigquery_dataset.b2e_agents[0].dataset_id
  role       = "roles/bigquery.dataViewer"
  member     = "serviceAccount:${google_service_account.b2e_finance[0].email}"
}

resource "google_project_iam_member" "finance_bq_job_user" {
  count   = var.enable_b2e_finance ? 1 : 0
  project = var.project_id
  role    = "roles/bigquery.jobUser"
  member  = "serviceAccount:${google_service_account.b2e_finance[0].email}"
}

resource "google_project_iam_member" "finance_vertex_user" {
  count   = var.enable_b2e_finance ? 1 : 0
  project = var.project_id
  role    = "roles/aiplatform.user"
  member  = "serviceAccount:${google_service_account.b2e_finance[0].email}"
}

resource "google_storage_bucket_iam_member" "finance_okf_viewer" {
  count  = var.enable_b2e_finance ? 1 : 0
  bucket = google_storage_bucket.b2e_okf[0].name
  role   = "roles/storage.objectViewer"
  member = "serviceAccount:${google_service_account.b2e_finance[0].email}"
}

# --- Plane 1B: B2E Ops Graph & Non-LLM CQRS Executor (TB-1 Split) ---

resource "google_service_account" "b2e_ops_proposer" {
  count        = var.enable_b2e_ops_spanner ? 1 : 0
  account_id   = "guoglestore-ops-sa"
  display_name = "GougleStore B2E Ops Proposer Agent SA (No Direct ERP Write)"
}

resource "google_service_account" "b2e_ops_executor" {
  count        = var.enable_b2e_ops_spanner ? 1 : 0
  account_id   = "guoglestore-ops-exec-sa"
  display_name = "GougleStore B2E Ops Non-LLM Executor SA"
}

resource "google_spanner_instance" "b2e_graph" {
  count            = var.enable_b2e_ops_spanner ? 1 : 0
  name             = "guoglestore-graph"
  config           = "regional-${var.region}"
  display_name     = "GougleStore Supply-Chain Property Graph"
  processing_units = var.spanner_processing_units
  edition          = "ENTERPRISE"
  labels           = local.common_labels
}

resource "google_project_iam_member" "ops_proposer_vertex_user" {
  count   = var.enable_b2e_ops_spanner ? 1 : 0
  project = var.project_id
  role    = "roles/aiplatform.user"
  member  = "serviceAccount:${google_service_account.b2e_ops_proposer[0].email}"
}

resource "google_storage_bucket_iam_member" "ops_proposer_okf_viewer" {
  count  = var.enable_b2e_ops_spanner ? 1 : 0
  bucket = google_storage_bucket.b2e_okf[0].name
  role   = "roles/storage.objectViewer"
  member = "serviceAccount:${google_service_account.b2e_ops_proposer[0].email}"
}

resource "google_pubsub_topic_iam_member" "ops_executor_cdc_publisher" {
  count  = var.enable_b2e_ops_spanner ? 1 : 0
  topic  = google_pubsub_topic.catalog_cdc.name
  role   = "roles/pubsub.publisher"
  member = "serviceAccount:${google_service_account.b2e_ops_executor[0].email}"
}

# --- Plane 2: B2C Customer Shopping Agent (TB-2 & TB-4 Isolated) ---

resource "google_service_account" "b2c_shop" {
  count        = var.enable_b2c_shop ? 1 : 0
  account_id   = "gougleshop-b2c-sa"
  display_name = "GougleShop B2C Shopping Agent SA (Zero B2E Access)"
}

resource "google_storage_bucket" "b2c_customer_okf" {
  count                       = var.enable_b2c_shop ? 1 : 0
  name                        = "${var.project_id}-b2c-okf-${var.environment}"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  labels                      = local.common_labels
}

resource "google_firestore_database" "b2c_shop" {
  count       = var.enable_b2c_shop ? 1 : 0
  name        = "gougle-shop"
  location_id = var.region
  type        = "FIRESTORE_NATIVE"
}

resource "google_storage_bucket_iam_member" "b2c_okf_viewer" {
  count  = var.enable_b2c_shop ? 1 : 0
  bucket = google_storage_bucket.b2c_customer_okf[0].name
  role   = "roles/storage.objectViewer"
  member = "serviceAccount:${google_service_account.b2c_shop[0].email}"
}

resource "google_secret_manager_secret" "b2c_session_secret" {
  count     = var.enable_b2c_shop ? 1 : 0
  secret_id = "gougleshop-session-secret-${var.environment}"
  labels    = local.common_labels
  replication {
    auto {}
  }
}

resource "google_secret_manager_secret" "b2c_pg_webhook_secret" {
  count     = var.enable_b2c_shop ? 1 : 0
  secret_id = "gougleshop-pg-webhook-secret-${var.environment}"
  labels    = local.common_labels
  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_iam_member" "b2c_session_secret_accessor" {
  count     = var.enable_b2c_shop ? 1 : 0
  secret_id = google_secret_manager_secret.b2c_session_secret[0].secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.b2c_shop[0].email}"
}

resource "google_secret_manager_secret_iam_member" "b2c_pg_secret_accessor" {
  count     = var.enable_b2c_shop ? 1 : 0
  secret_id = google_secret_manager_secret.b2c_pg_webhook_secret[0].secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.b2c_shop[0].email}"
}

resource "google_pubsub_subscription" "b2c_catalog_cdc" {
  count                   = var.enable_b2c_shop ? 1 : 0
  name                    = "gougleshop-catalog-cdc-${var.environment}"
  topic                   = google_pubsub_topic.catalog_cdc.id
  enable_message_ordering = true
  labels                  = local.common_labels
  dead_letter_policy {
    dead_letter_topic     = google_pubsub_topic.catalog_cdc_dlq.id
    max_delivery_attempts = 5
  }
}

resource "google_pubsub_subscription_iam_member" "b2c_cdc_subscriber" {
  count        = var.enable_b2c_shop ? 1 : 0
  subscription = google_pubsub_subscription.b2c_catalog_cdc[0].name
  role         = "roles/pubsub.subscriber"
  member       = "serviceAccount:${google_service_account.b2c_shop[0].email}"
}

resource "google_project_iam_member" "b2c_firestore_user" {
  count   = var.enable_b2c_shop ? 1 : 0
  project = var.project_id
  role    = "roles/datastore.user"
  member  = "serviceAccount:${google_service_account.b2c_shop[0].email}"
  condition {
    title      = "gougle_shop_database_only"
    expression = "resource.name == 'projects/${var.project_id}/databases/gougle-shop' || resource.name.startsWith('projects/${var.project_id}/databases/gougle-shop/')"
  }
}

resource "google_pubsub_topic_iam_member" "b2c_telemetry_publisher" {
  count  = var.enable_b2c_shop ? 1 : 0
  topic  = google_pubsub_topic.recsys_telemetry.name
  role   = "roles/pubsub.publisher"
  member = "serviceAccount:${google_service_account.b2c_shop[0].email}"
}

resource "google_project_iam_member" "b2c_vertex_user" {
  count   = var.enable_b2c_shop ? 1 : 0
  project = var.project_id
  role    = "roles/aiplatform.user"
  member  = "serviceAccount:${google_service_account.b2c_shop[0].email}"
}

# --- Plane 3: Fashion AI RecSys & Decision Model (TB-3 Margin-Isolated) ---

resource "google_service_account" "recsys" {
  count        = var.enable_recsys ? 1 : 0
  account_id   = "gouglestyle-recsys-sa"
  display_name = "GougleStyle Fashion RecSys Serving SA"
}

resource "google_storage_bucket" "recsys_artifacts" {
  count                       = var.enable_recsys ? 1 : 0
  name                        = "${var.project_id}-recsys-artifacts-${var.environment}"
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  labels                      = local.common_labels
}

resource "google_storage_bucket_iam_member" "recsys_artifact_viewer" {
  count  = var.enable_recsys ? 1 : 0
  bucket = google_storage_bucket.recsys_artifacts[0].name
  role   = "roles/storage.objectViewer"
  member = "serviceAccount:${google_service_account.recsys[0].email}"
}

resource "google_pubsub_subscription" "recsys_catalog_cdc" {
  count                   = var.enable_recsys ? 1 : 0
  name                    = "gouglestyle-catalog-cdc-${var.environment}"
  topic                   = google_pubsub_topic.catalog_cdc.id
  enable_message_ordering = true
  labels                  = local.common_labels
  dead_letter_policy {
    dead_letter_topic     = google_pubsub_topic.catalog_cdc_dlq.id
    max_delivery_attempts = 5
  }
}

resource "google_pubsub_subscription_iam_member" "recsys_cdc_subscriber" {
  count        = var.enable_recsys ? 1 : 0
  subscription = google_pubsub_subscription.recsys_catalog_cdc[0].name
  role         = "roles/pubsub.subscriber"
  member       = "serviceAccount:${google_service_account.recsys[0].email}"
}

resource "google_pubsub_topic_iam_member" "recsys_telemetry_publisher" {
  count  = var.enable_recsys ? 1 : 0
  topic  = google_pubsub_topic.recsys_telemetry.name
  role   = "roles/pubsub.publisher"
  member = "serviceAccount:${google_service_account.recsys[0].email}"
}

resource "google_project_iam_member" "recsys_vertex_user" {
  count   = var.enable_recsys ? 1 : 0
  project = var.project_id
  role    = "roles/aiplatform.user"
  member  = "serviceAccount:${google_service_account.recsys[0].email}"
}
