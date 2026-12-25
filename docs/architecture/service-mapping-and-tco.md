# 13-Service Mapping & Unified Latency / TCO Budget

## 1. Google Cloud <-> Vendor-Neutral <-> Local `$0` Fallback Mapping

| # | Area | Google Cloud Service | Planes | Vendor-Neutral Equivalent | Local Zero-Billing Fallback |
| :-: | :--- | :--- | :--- | :--- | :--- |
| 1 | Analytical DW & Semantic Catalog | **BigQuery** (+ dbt `AGENTS`) | B2E, RecSys | Snowflake / ClickHouse / Iceberg + dbt | `dbt-duckdb` + local Parquet/JSONL |
| 2 | Object & Knowledge Store | **Cloud Storage** (3-Bucket Split) | B2E, B2C, RecSys | S3 / MinIO / GCS | Local `okf_bundle/`, `okf_customer_bundle/`, `data/` |
| 3 | B2C Document & Vector Store | **Cloud Firestore Native** (4x `768d`) | B2C | MongoDB Atlas / Postgres pgvector | SQLite + in-memory cosine RRF |
| 4 | Supply-Chain Graph & CQRS OLTP | **Cloud Spanner Enterprise** | B2E | Neo4j + Distributed SQL (CockroachDB) | `networkx` + thread-safe SQLite store |
| 5 | Large-Scale ANN Index | **Vertex AI Vector Search** | RecSys | Milvus / Qdrant / OpenSearch k-NN | NumPy / FAISS in-memory matrix (`24.6 MB` for 12K SKUs) |
| 6 | Sub-2ms Hot State | **Memorystore for Redis** | RecSys, B2C | Self-managed Redis / Valkey | In-process LinUCB `A`/`b` & session dict |
| 7 | Cross-Plane Event Spine | **Pub/Sub** | B2E, B2C, RecSys | Apache Kafka / Redpanda | Local JSON event fixtures (`RecallSyncEvent`) |
| 8 | LLM & Multimodal Embeddings | **Vertex AI** (Gemini + Embeddings) | B2E, B2C, RecSys | Managed LLM API + OpenCLIP | Deterministic mock LLM + local OpenCLIP ViT-B-32 |
| 9 | Serverless API Runtime | **Cloud Run** | B2E, B2C, RecSys | Knative / AWS Fargate / Kubernetes | Local `uvicorn` (`:8080`, `:8081`, `:8082`) |
| 10 | Managed Agent Runtime | **Vertex AI Agent Engine** | B2E | Self-hosted A2A runtime | Local A2A ASGI server |
| 11 | Enterprise Chat Front Door | **Gemini Enterprise** | B2E | Internal Slack/Teams + A2A router | Local A2A JSON-RPC client |
| 12 | Secret Management | **Secret Manager** | B2E, B2C, RecSys | HashiCorp Vault / AWS Secrets Manager | Local `.env` (never committed) |
| 13 | Identity, Access & Edge WAF | **Cloud IAM & Cloud Armor** | B2E, B2C, RecSys | OIDC IdP + Envoy/Cloudflare WAF | Local RS256/HS256 JWT + `429`/`413` middleware |

---

## 2. Unified Latency & Unit Economics Summary (Verified Ground Truth)

All figures below come directly from the measured benchmark JSONs in the three companion repositories:

| Plane | Workload | Measured Latency | Measured Cost / Unit Economics | Source |
| :--- | :--- | :--- | :--- | :--- |
| **B2E (`gougle-store`)** | Finance ReAct SQL + OKF (`v3`) | Cache-free live eval (`-83%` bytes scanned) | `$7.72` full 72-run / 870-call eval; Ops 18Q `$0.444` | `gougle-store/eval/results/` |
| **B2C (`gougle-shop`)** | 2-Tier SSE Shopping Agent (`v2`) | Cloud Run live SSE `0.81-1.27s` (fast/compare) / `2.00-2.86s` (recall/security), Dev `v2` FB p50 `2.01s`, full p50 `4.5s` | `$5.12/1K` turns (Dev), `$6.70/1K` turns (Holdout, `-55.2%` vs control), `$0` Idle (`min-instances=0`) | `gougle-shop/eval/results/cloudrun_smoke.json`, `exp5_prompt_router_hillclimb.json` |
| **RecSys (`gougle-style`)** | 4-Stage Fashion RecSys (1M req/month) | Stage 1 fusion `p95 2.20 ms`, Stage 2 `p50 0.009 ms`, Serverless Hybrid serving `p95 35-65 ms`, NDCG@10 `0.3270`, Test ECE `0.00877` (`1.71x` drop) | `$92/mo` Serverless Hybrid (`$0` idle) / `$165/mo` Managed Vector / `$680/mo` Full Enterprise vs `$1,150/mo` Pure-LLM (`3.5-flash-lite`) | `gougle-style/eval/results/exp1_retrieval.json`, `exp2_ranking.json`, `exp5_cloud_tco.json` |
