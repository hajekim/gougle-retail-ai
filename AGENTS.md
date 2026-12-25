# AGENTS.md — Gougle Retail AI Unified Platform Hub

Self-contained operating manual for coding agents (Google Antigravity, Claude Code, Codex, Cursor) working on the unified 3-plane Retail AI platform (`gougle-store` [B2E] + `gougle-shop` [B2C] + `gougle-style` [RecSys]).

## 1. Repository Role & Non-Duplication Rule

- This repository is the **architecture, trust-boundary contract, Terraform foundation, and workspace orchestration hub**.
- **Never copy-paste application source trees** from `gougle-store`, `gougle-shop`, or `gougle-style` into this repository. Instead, link existing sibling checkouts (`python -m scripts.bootstrap_workspace link`) or clone them into gitignored `./repos/` (`python -m scripts.bootstrap_workspace clone`).
- `resources/platform_manifest.json` is the **Single Source of Truth** for all 3 plane repo commits, 19 blog post URLs, 4 trust boundaries, 5 IAM service accounts, and 13 Google Cloud services. Update the manifest first when any plane changes, then run `python -m contracts.verify_platform --check-siblings`.

## 2. Hard Invariants (Never Weaken)

1. **TB-1 (B2E LoB & Executor Separation)**: `guoglestore-finance-sa` is read-only BigQuery/GCS. `guoglestore-ops-sa` can only propose (`ActionProposals` column-limited `INSERT`). Only non-LLM `guoglestore-ops-exec-sa` updates execution leases and calls the `https://` ERP webhook after Maker-Checker SoD verification.
2. **TB-2 (B2E -> B2C 17-Field Allowlist Projection)**: Only keys in `contracts.schemas.PUBLIC_PRODUCT_ALLOWLIST` may enter B2C serving stores. Any survival of `cost_krw`, `supplier_id`, `wholesale_margin_pct`, `internal_settlement_note`, `warehouse_bin_code`, `vendor_rebate_rate`, or matching Korean/English leak tokens MUST raise `TrustBoundaryViolationError`.
3. **TB-3 (RecSys Margin Isolation & Hard Filtering)**: Stage 3 Slate Optimizer may consume `margin_rate` server-side inside private VPC/IAM boundaries, but `sanitize_recsys_slate()` MUST strip all margin/cost/supplier fields (`margin_rate`, `margin_pct`, `net_margin_krw`, `cost_krw`, `supplier_id`) and drop any `is_recalled=True` or `in_stock=False` item before returning results to B2C (`POST /api/recommend`).
4. **TB-4 (B2C Edge & Payment Safety)**: `gougleshop-b2c-sa` has zero BigQuery and zero Spanner permissions. Checkout and recall submission remain Customer-in-the-Loop REST endpoints with HMAC-SHA256 PG webhooks and distinct `SESSION_SECRET` / `PG_WEBHOOK_SECRET`.
5. **Terraform Least Privilege**: `infra/terraform/*.tf` MUST NEVER contain `roles/owner`, `roles/editor`, `allUsers`, or `0.0.0.0/0`. Every bucket MUST enforce `uniform_bucket_level_access = true` and `public_access_prevention = "enforced"`.

## 3. Local Zero-Billing Verification Commands

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
.venv/bin/python -m contracts.verify_platform --check-siblings
.venv/bin/pytest tests/ -v
.venv/bin/python -m scripts.bootstrap_workspace status
```

## 4. Companion Plane Repositories

| Plane | Repo | Default Local Port | Local Test Gate |
| :--- | :--- | :---: | :--- |
| **B2E** | `https://github.com/hajekim/gougle-store` | `8080` | `pytest tests/ -v` (62 tests) + `dbt build --target duckdb` |
| **B2C** | `https://github.com/hajekim/gougle-shop` | `8081` | `pytest tests/ -v` (21 tests) + `python -m eval.run_b2c_eval` (10 checks) |
| **RecSys** | `https://github.com/hajekim/gougle-style` | `8082` | `pytest tests/ -v` (4 tests) |
