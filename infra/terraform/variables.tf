variable "project_id" {
  type        = string
  description = "Google Cloud project ID for the unified Gougle Retail AI Platform."
}

variable "region" {
  type        = string
  default     = "asia-northeast3"
  description = "Primary Google Cloud region (Seoul)."
}

variable "environment" {
  type        = string
  default     = "dev"
  description = "Deployment environment (dev or prod)."

  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "environment must be either 'dev' or 'prod'."
  }
}

variable "enable_b2e_finance" {
  type        = bool
  default     = true
  description = "Enable Plane 1A (B2E Finance BigQuery datasets, OKF bucket, and read-only SA)."
}

variable "enable_b2e_ops_spanner" {
  type        = bool
  default     = false
  description = "Enable Plane 1B (B2E Ops Cloud Spanner Enterprise Graph & CQRS HITL executor SA)."
}

variable "enable_b2c_shop" {
  type        = bool
  default     = true
  description = "Enable Plane 2 (B2C GougleShop Firestore Native DB, customer OKF bucket, and B2C SA)."
}

variable "enable_recsys" {
  type        = bool
  default     = true
  description = "Enable Plane 3 (GougleStyle RecSys artifact bucket, Pub/Sub telemetry topics, and RecSys SA)."
}

variable "spanner_processing_units" {
  type        = number
  default     = 100
  description = "Cloud Spanner Enterprise processing units when enable_b2e_ops_spanner is true."
}

variable "onprem_erp_base_url" {
  type        = string
  default     = "https://erp.internal.example.com"
  description = "Private HTTPS ERP webhook endpoint reached via Direct VPC Egress."

  validation {
    condition     = startswith(var.onprem_erp_base_url, "https://")
    error_message = "onprem_erp_base_url must use https://."
  }
}
