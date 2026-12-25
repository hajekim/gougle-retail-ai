output "catalog_cdc_topic" {
  value       = google_pubsub_topic.catalog_cdc.id
  description = "Pub/Sub topic for cross-plane stockout and recall CDC sync."
}

output "recsys_telemetry_topic" {
  value       = google_pubsub_topic.recsys_telemetry.id
  description = "Pub/Sub topic for RecSys impressions, clicks, and OPE propensity logs."
}

output "service_accounts" {
  value = {
    b2e_finance      = var.enable_b2e_finance ? google_service_account.b2e_finance[0].email : null
    b2e_ops_proposer = var.enable_b2e_ops_spanner ? google_service_account.b2e_ops_proposer[0].email : null
    b2e_ops_executor = var.enable_b2e_ops_spanner ? google_service_account.b2e_ops_executor[0].email : null
    b2c_shop         = var.enable_b2c_shop ? google_service_account.b2c_shop[0].email : null
    recsys           = var.enable_recsys ? google_service_account.recsys[0].email : null
  }
  description = "Dedicated least-privilege IAM service accounts across all 3 planes."
}

output "onprem_erp_base_url" {
  value       = var.enable_b2e_ops_spanner ? var.onprem_erp_base_url : null
  description = "Configured HTTPS ERP webhook base URL for the non-LLM ops-executor."
}
