# Cross-Plane Integration Contracts

This document specifies the three concrete runtime integration flows connecting `gougle-store` (B2E), `gougle-shop` (B2C), and `gougle-style` (RecSys). All payload invariants are enforced by [`contracts/schemas.py`](../../contracts/schemas.py) and tested in [`tests/test_platform_contracts.py`](../../tests/test_platform_contracts.py).

## End-to-End Closed-Loop Sequence

```mermaid
sequenceDiagram
    participant B2E as Plane 1: B2E Ops & DW (gougle-store)
    participant Gate as TB-2 Projection & Pub/Sub CDC
    participant B2C as Plane 2: B2C Shopping Agent (gougle-shop)
    participant Rec as Plane 3: Fashion RecSys (gougle-style)

    B2E->>Gate: Product ledger + Recall/Stockout CDC event
    Gate->>B2C: 17-field public catalog + is_recalled=true (Firestore)
    Gate->>Rec: Hard Stockout / Recall mask update (<5s Redis/Index)
    B2C->>Rec: POST /api/recommend (user_id, month, session_item_ids)
    Rec-->>B2C: Top-10 Slate (TB-3 sanitized: zero margin_rate/cost_krw)
    B2C->>Gate: Orders, clicks, impressions & OPE propensities
    Gate->>B2E: BigQuery Raw -> dbt Mart & RecSys T+1 retraining
```

---

## Flow A: B2E Ledger -> B2C Public Catalog Projection (TB-2)

- **Producer**: `gougle-store` (`guoglestore_raw.products` / `guoglestore_mart`)
- **Consumer**: `gougle-shop` (`shop_data/projection.py` -> Seoul Firestore `products` collection)
- **Contract**: `contracts.schemas.project_b2e_to_b2c(ledger_row)`
  - Keeps **only** the 17 allowlisted fields (`sku_id`, `product_name`, `category_l1`, `category_l2`, `list_price_krw`, `price_version`, `tags`, `description`, `specs_summary`, `shipping_badge`, `gift_wrapping_available`, `monthly_sales_count`, `rating_avg`, `review_count`, `is_recalled`, `recall_notice_ref`, `embedding_768`).
  - Strips all 6 confidential B2E columns (`cost_krw`, `supplier_id`, `wholesale_margin_pct`, `internal_settlement_note`, `warehouse_bin_code`, `vendor_rebate_rate`) and fails fast on any leaked token in free-text fields.

---

## Flow B: B2C Shopping Agent <-> Fashion RecSys API (TB-3)

- **Caller**: `gougle-shop` (`gougleshop-b2c-sa`, IAM OIDC authenticated)
- **Callee**: `gougle-style` (`POST /api/recommend`, private Cloud Run service)
- **Request Payload (`RecSysRecommendRequest`)**:
  ```json
  {
    "user_id": "CUST-0001",
    "month": 10,
    "top_k": 10,
    "max_per_brand": 2,
    "min_cold_start_slots": 1,
    "session_item_ids": ["SKU-OUTER-102", "SKU-KNIT-044"]
  }
  ```
- **Response Sanitization (`sanitize_recsys_slate`)**:
  - Stage 3 Slate Optimizer uses `margin_rate` internally to balance calibrated CTR, gross margin, Seoul seasonal fit, and core-size availability.
  - Before leaving `gougle-style`, `sanitize_recsys_slate()` removes `margin_rate`, `margin_pct`, `net_margin_krw`, `cost_krw`, `wholesale_cost`, and `supplier_id`, and guarantees zero `is_recalled=true` or `in_stock=false` items reach the shopper UI or LLM context.

---

## Flow C: B2E Recall & Stockout -> B2C + RecSys CDC Loop

When `gougle-store` Ops detects a defective component via Cloud Spanner Property Graph Blast Radius and approves a recall action:

1. A `RecallSyncEvent` is published to Pub/Sub (`gougle-catalog-cdc-<env>`):
   ```json
   {
     "event_id": "EVT-2026-0918-01",
     "sku_id": "SKU-ELEC-001",
     "event_type": "RECALL_ACTIVATED",
     "is_recalled": true,
     "in_stock": false,
     "recall_notice_ref": "okf_customer_bundle/notices/sku-elec-001-recall.md"
   }
   ```
2. **B2C (`gougle-shop`)** sets `is_recalled = true` in Firestore, blocking checkout and surfacing the free recall intake card (`POST /api/returns/request`).
3. **RecSys (`gougle-style`)** updates the Stage 1 hard filter mask in Memorystore Redis / Vector Search within `< 5s`, preventing recalled or stockout SKUs from entering Stage 1 Top-200 candidates.
4. **Feedback Loop**: B2C orders, clicks, and RecSys OPE propensity logs stream back through Pub/Sub (`gougle-recsys-telemetry-<env>`) to BigQuery for dbt revenue marts and T+1 LightGBM/Bandit retraining.
