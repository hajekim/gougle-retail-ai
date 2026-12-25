# Gougle Retail AI Platform (`gougle-retail-ai`)

Unified architecture, cross-plane trust-boundary contracts, Terraform IaC foundation, and resource hub combining three Korean Retail AI reference implementations into one coherent 3-plane platform:

1. **Plane 1 — B2E Enterprise Data & Operations Agent ([`hajekim/gougle-store`](https://github.com/hajekim/gougle-store))**: BigQuery + dbt `AGENTS` schema, Cloud Storage OKF v0.3, LangGraph Finance/Ops LoB agents, A2A v0.3/v1.0 on Cloud Run & Vertex AI Agent Engine, Gemini Enterprise front door, and Cloud Spanner Enterprise Property Graph + CQRS HITL.
2. **Plane 2 — B2C Customer Shopping Agent ([`hajekim/gougle-shop`](https://github.com/hajekim/gougle-shop))**: B2E-to-B2C 17-field allowlist projection gate, Seoul Cloud Firestore Native (4x `768d` composite vector indexes) Korean Hybrid RRF search, Zero-Trust Korean commerce pricing & 2-step HMAC-SHA256 PG state machine, LangGraph 2-tier tool-triggered escalation (`gemini-3.5-flash-lite` -> `gemini-3.8-flash`), real-time SSE GenUI, and `FirestoreCheckpointSaver`.
3. **Plane 3 — Fashion AI Multi-Stage Recommendation Engine ([`hajekim/gougle-style`](https://github.com/hajekim/gougle-style))**: Leak-free 4-window fashion benchmark (`12,000` SKUs, `98,376` users, `459,908` interactions), OpenCLIP ViT-B-32 / Vertex AI `gemini-embedding-2`, Stage 1 4-channel retrieval + hard stockout filter, Stage 2 calibrated LightGBM, Stage 3 LinUCB/Thompson Bandit + multi-objective slate optimizer, and Stage 4 async/triggered Gemini LLM.

Instead of copy-pasting source trees across repositories, this hub owns the **shared architecture blueprints**, **executable cross-plane trust-boundary contracts (`contracts/`)**, **single-source-of-truth manifest (`resources/platform_manifest.json`)**, **unified least-privilege Terraform foundation (`infra/terraform/`)**, and a **workspace bootstrapper (`scripts/bootstrap_workspace.py`)** that links or clones the three plane repositories on demand.

---

## Unified Reference Architectures

### Vendor-Neutral 3-Plane Reference Architecture
![Vendor-Neutral Unified Retail AI Reference Architecture](docs/assets/01-vendor-neutral-unified-retail-ai-arch.svg)

### Google Cloud 3-Plane Reference Architecture (13 Services, 5 IAM SAs, 4 Trust Boundaries)
![Google Cloud Unified Retail AI Reference Architecture](docs/assets/02-google-cloud-unified-retail-ai-arch.svg)

---

## 3-Plane Comparison & Verified Benchmarks

| Dimension | Plane 1: B2E (`gougle-store`) | Plane 2: B2C (`gougle-shop`) | Plane 3: RecSys (`gougle-style`) |
| :--- | :--- | :--- | :--- |
| **Target Actor** | Internal Finance & Ops employees | External online shoppers | Storefront feed, PDP & B2C shopping agent |
| **Core Runtime** | Cloud Run A2A + Vertex AI Agent Engine + Gemini Enterprise | Cloud Run (`min-instances=0`, `$0` Idle) + React/Vite SSE | Cloud Run FastAPI + Memorystore Redis + Vector Search |
| **Primary Data Store** | BigQuery (`raw`/`mart`/`agents`) + GCS OKF + Spanner Graph | Cloud Firestore Native (`gougle-shop`, 4x `768d` vector) | BigQuery (4-window DW) + GCS (images/models) + Redis |
| **AI / ML Models** | `gemini-3.8-flash` (Finance), `gemini-4-neon` (Ops), `gemini-4-hydrogen` (Router) | `gemini-3.5-flash-lite` -> `gemini-3.8-flash` + `gemini-embedding-001` | OpenCLIP / `gemini-embedding-2` + ALS + Two-Tower + LightGBM + LinUCB + Async `3.5-flash-lite` |
| **Trust Boundary** | **TB-1**: LoB SA split + Spanner FGAC + RS256/IAP Maker-Checker SoD | **TB-2**: 17-field allowlist projection; **TB-4**: BOLA-proof & HMAC PG | **TB-3**: Server-side `margin_rate` optimization, zero margin/cost in public response |
| **Verified Metrics** | Finance Dev `100% (5/5)`, `-83%` bytes; Ops `0.0%` unauthorized write; `62` tests | `18/18` live smoke; Dev `100% (12/12)`; `-55.2%` cost (`$5.12-$6.70/1K turns`); `21` tests | Serving `p95 35-65 ms` (S1 `2.20 ms`); NDCG@10 `0.3270`; ECE `0.0088`; `$92/mo` (1M/mo, `$0` idle) |
| **Blog Series** | [7-Part B2E Series](docs/series-index.md#plane-1-gouglestore-b2e-7-parts) | [6-Part B2C Series](docs/series-index.md#plane-2-gougleshop-b2c-6-parts) | [6-Part RecSys Series](docs/series-index.md#plane-3-gouglestyle-recsys-6-parts) |

---

## Live Google Cloud 3-Plane Verification Captures

All 3 planes (`guoglestore-finance-a2a` / `guoglestore-ops-a2a` + Cloud Spanner Enterprise `100 PU`, `gougle-shop` + Seoul Firestore Native, and `gougle-style` + Seoul Memorystore Redis `7.2` via Direct VPC Egress) were deployed simultaneously and verified end-to-end under `--no-allow-unauthenticated` IAM protection:

- Cloud Run 3-Plane Services: [`docs/assets/03-live-cloudrun-3planes.png`](docs/assets/03-live-cloudrun-3planes.png)
- Cloud Spanner Enterprise Property Graph: [`docs/assets/04-live-spanner-enterprise.png`](docs/assets/04-live-spanner-enterprise.png)
- Seoul Memorystore Redis (`7.2`): [`docs/assets/05-live-memorystore-redis.png`](docs/assets/05-live-memorystore-redis.png)
- Live `gougle-style` `POST /api/recommend` (240-SKU Cloud Run serving fixture, `6.19 ms` warm, `tb3_margin_stripped: true`): [`docs/assets/06-live-gouglestyle-api.png`](docs/assets/06-live-gouglestyle-api.png)
- Live `gougle-shop` B2C Shopping Agent UI: [`docs/assets/07-live-gougleshop-ui.png`](docs/assets/07-live-gougleshop-ui.png)

---

## Architecture & Resource Index

- **Single Source of Truth**: [`resources/platform_manifest.json`](resources/platform_manifest.json) (3 planes, 4 trust boundaries, 5 IAM SAs, 13 GCP services, 19 blog posts)
- **Trust Boundaries & IAM Isolation**: [`docs/architecture/trust-boundaries-and-iam.md`](docs/architecture/trust-boundaries-and-iam.md)
- **Cross-Plane Integration Contracts**: [`docs/architecture/cross-plane-integration.md`](docs/architecture/cross-plane-integration.md)
- **13-Service Mapping & Unified TCO**: [`docs/architecture/service-mapping-and-tco.md`](docs/architecture/service-mapping-and-tco.md)
- **Complete 19-Post Reading Map**: [`docs/series-index.md`](docs/series-index.md)
- **Unified Terraform Foundation**: [`infra/terraform/README.md`](infra/terraform/README.md)

---

## Quickstart (Zero-Billing Local Verification)

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e ".[dev]"

# 1. Verify platform manifest, TB-2/TB-3 trust boundaries, and recall invariants
.venv/bin/python -m contracts.verify_platform

# 2. Run all unit, boundary, and Terraform least-privilege tests
.venv/bin/pytest tests/ -v

# 3. Check or link/clone the 3 companion plane repositories (gougle-store, gougle-shop, gougle-style)
.venv/bin/python -m scripts.bootstrap_workspace status
.venv/bin/python -m scripts.bootstrap_workspace link   # links existing ../gougle-* sibling checkouts
# .venv/bin/python -m scripts.bootstrap_workspace clone # or clones all 3 from GitHub into ./repos/
```

---

## Progressive Adoption Tiers

| Tier | Scope | Idle Cloud Cost | What to Run |
| :--- | :--- | :--- | :--- |
| **Tier 0: Local Hub & Tests** | Verify unified contracts + run local DuckDB/SQLite/OpenCLIP tests in all 3 repos | `$0` | `pytest` + `bootstrap_workspace.py` |
| **Tier 1: Serverless B2C + RecSys** | Deploy `gougle-shop` (Firestore + Cloud Run) + `gougle-style` API (`min-instances=0`) | `$0` | `infra/terraform/environments/tier1-serverless.tfvars.example` |
| **Tier 2: + B2E Finance Analytics** | Add BigQuery `mart`/`agents` + Finance Read-Only A2A agent | Pay-per-use | Enable `enable_b2e_finance = true` |
| **Tier 3: Full Enterprise 3-Plane** | Add Spanner Enterprise Graph + FGAC Proposer/Executor HITL + Gemini Enterprise | Spanner 100 PU+ | `infra/terraform/environments/tier3-enterprise.tfvars.example` |

---

## Starter Prompts for Coding Agents

Open this repository with Google Antigravity, Claude Code, Codex, or Cursor (`AGENTS.md` and `CLAUDE.md` included):

- `"Read AGENTS.md, run contracts.verify_platform and pytest, then check the status of all 3 companion plane repositories."`
- `"Using docs/architecture/cross-plane-integration.md and contracts/schemas.py, wire gougle-shop's product discovery flow to call gougle-style's POST /api/recommend endpoint while preserving TB-3 margin isolation."`
- `"Prepare a Tier 1 Serverless Terraform plan (infra/terraform/environments/tier1-serverless.tfvars.example) for project <PROJECT_ID> in asia-northeast3 without enabling Spanner."`
