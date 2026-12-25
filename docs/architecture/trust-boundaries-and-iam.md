# Trust Boundaries & IAM Isolation Matrix

Unifying B2E enterprise agents, B2C shopping agents, and a margin-aware fashion recommendation engine under one retail organization requires **four hard trust boundaries** enforced in code and Cloud IAM rather than in LLM system prompts.

## 1. The Four Hard Trust Boundaries

| Boundary | Planes | Risk Mitigated | Deterministic Enforcement |
| :--- | :--- | :--- | :--- |
| **TB-1** | B2E Finance vs B2E Ops vs Ops Executor | Cross-LoB data access, unauthorized ERP writes, prompt-injected approval bypass | Dedicated SAs (`guoglestore-finance-sa`, `guoglestore-ops-sa`, `guoglestore-ops-exec-sa`), Spanner column-level FGAC, non-LLM `ops-executor`, RS256/IAP Maker-Checker SoD |
| **TB-2** | B2E Ledger -> B2C Catalog | Wholesale cost (`cost_krw`), supplier IDs (`SUP-OEM-*`), settlement holds, or internal margins leaking into public search or chat | 17-field `PUBLIC_PRODUCT_ALLOWLIST` + fail-fast `ProjectionLeakError` / `TrustBoundaryViolationError` at ingestion (`contracts/schemas.py`) |
| **TB-3** | RecSys Engine -> B2C Agent/UI | Margin-aware Stage 3 slate optimizer exposing raw `margin_rate`/`cost_krw`, or recommending recalled/out-of-stock SKUs | Server-side margin scoring inside private IAM boundary + `sanitize_recsys_slate()` stripping forbidden fields and dropping `is_recalled`/`!in_stock` items |
| **TB-4** | B2C Shopper Edge -> Commerce Backend | IDOR/BOLA order hijacking, prompt-injected price/coupon forgery, poisoned UGC reviews, fake PG callbacks | Server-side `customer_id` injection, customer-scoped `idempotency_key`, SHA-256 `cart_hash`, HMAC-SHA256 PG webhook (`PG_WEBHOOK_SECRET`), `<untrusted_customer_review>` tag isolation |

## 2. Five Least-Privilege IAM Service Accounts

Defined declaratively in [`infra/terraform/main.tf`](../../infra/terraform/main.tf) and verified by `tests/test_platform_contracts.py`:

| Service Account | Plane | Permitted Resources | Explicitly Denied |
| :--- | :--- | :--- | :--- |
| `guoglestore-finance-sa` | B2E Finance | BigQuery `guoglestore_mart`/`agents` Data Viewer + Job User (500MB cap), B2E OKF GCS Viewer | Spanner, Firestore, ERP webhooks, write queries |
| `guoglestore-ops-sa` | B2E Ops | Spanner FGAC `guoglestore_ops_proposer` (Graph read + column-limited `ActionProposals` INSERT), B2E OKF GCS Viewer | Spanner status/lease `UPDATE`, ERP webhooks, BigQuery |
| `guoglestore-ops-exec-sa` | B2E Ops Executor (Non-LLM) | Spanner FGAC `guoglestore_ops_executor` (lease/status `UPDATE`), Direct VPC Egress to `https://` ERP | Vertex AI LLM invocation, Firestore, BigQuery |
| `gougleshop-b2c-sa` | B2C Shop | Cloud Firestore (`gougle-shop` DB only), B2C Customer OKF GCS Viewer, Vertex AI User, Secret Manager (`SESSION_SECRET`, `PG_WEBHOOK_SECRET`), IAM invoker to RecSys API | BigQuery, Spanner, B2E OKF bucket, ERP webhooks |
| `gouglestyle-recsys-sa` | RecSys | RecSys Artifact GCS Viewer, Memorystore Redis, Vector Search, Pub/Sub Telemetry Publisher, Vertex AI User | Spanner, ERP webhooks, B2C order/payment writes |

## 3. Responsibility Split: Prompt vs Code vs Cloud IAM

| Control | System Instruction (Prompt) | Deterministic Application Code | Cloud IAM / Infrastructure |
| :--- | :---: | :---: | :---: |
| Tone, language, response format | Primary | Output schema / SSE framing | N/A |
| SQL read-only & 500MB byte cap | Advisory | Lexical AST scanner + `dry_run` | Dataset-scoped `dataViewer` + `maximum_bytes_billed` |
| B2E cost/supplier non-disclosure | Advisory | 17-field allowlist + regex output guard | Separate GCS buckets + zero BQ/Spanner IAM on B2C SA |
| Margin-aware RecSys without leak | N/A | `sanitize_recsys_slate()` field stripper | Private Cloud Run IAM ingress on RecSys API |
| Payment & ERP side effects | Forbidden to execute | HMAC PG state machine / Lease CAS executor | Non-LLM executor SA + Direct VPC Egress + Secret Manager |
