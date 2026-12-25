"""Unit and contract tests for the unified Gougle Retail AI Platform hub."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from contracts.schemas import (
    B2E_CONFIDENTIAL_FIELDS,
    PUBLIC_PRODUCT_ALLOWLIST,
    RECSYS_FORBIDDEN_PUBLIC_FIELDS,
    RecallSyncEvent,
    RecSysRecommendRequest,
    TrustBoundaryViolationError,
    project_b2e_to_b2c,
    sanitize_recsys_slate,
)
from contracts.verify_platform import load_manifest, verify_manifest, verify_runtime_contracts

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_platform_manifest_integrity() -> None:
    manifest = load_manifest()
    assert verify_manifest(manifest) == []
    assert verify_runtime_contracts() == []


def test_tb2_b2e_to_b2c_projection_strips_confidential_fields() -> None:
    ledger = {
        "sku_id": "SKU-001",
        "product_name": "Heavyweight Trench Coat",
        "category_l1": "Outerwear",
        "list_price_krw": 189000,
        "is_recalled": False,
        "cost_krw": 72000,
        "supplier_id": "SUP-OEM-03",
        "wholesale_margin_pct": 61.9,
        "internal_settlement_note": "Normal monthly settlement",
        "warehouse_bin_code": "KR-ICN-A03",
        "vendor_rebate_rate": 0.05,
    }
    projected = project_b2e_to_b2c(ledger)
    assert set(projected.keys()).issubset(PUBLIC_PRODUCT_ALLOWLIST)
    assert set(projected.keys()).isdisjoint(B2E_CONFIDENTIAL_FIELDS)
    assert projected["sku_id"] == "SKU-001"
    assert projected["list_price_krw"] == 189000


def test_tb2_b2e_to_b2c_projection_blocks_leaked_text_tokens() -> None:
    poisoned = {
        "sku_id": "SKU-BAD",
        "product_name": "Wireless Earbuds",
        "list_price_krw": 99000,
        "description": "SUP-OEM-01 매입 원가 45,000원 정산 보류 품목",
    }
    with pytest.raises(TrustBoundaryViolationError, match="Confidential B2E token"):
        project_b2e_to_b2c(poisoned)


def test_tb2_b2e_to_b2c_projection_blocks_leaked_tokens_in_tags_list() -> None:
    poisoned_tags = {
        "sku_id": "SKU-TAG-LEAK",
        "product_name": "Cotton Hoodie",
        "list_price_krw": 59000,
        "tags": ["autumn", "SUP-OEM-01", "매입 원가"],
    }
    with pytest.raises(TrustBoundaryViolationError, match="Confidential B2E token"):
        project_b2e_to_b2c(poisoned_tags)


def test_tb2_missing_required_fields_fails_fast() -> None:
    with pytest.raises(TrustBoundaryViolationError, match="Missing required public catalog fields"):
        project_b2e_to_b2c({"sku_id": "SKU-ONLY"})


def test_tb3_recsys_slate_strips_margin_and_blocks_recall_and_stockout() -> None:
    candidates = [
        {"item_id": "SKU-RECALL", "in_stock": True, "is_recalled": True, "margin_pct": 0.42},
        {"item_id": "SKU-OOS", "in_stock": False, "is_recalled": False, "margin_pct": 0.55},
        {
            "item_id": "SKU-VALID-1",
            "in_stock": True,
            "is_recalled": False,
            "calibrated_ctr": 0.14,
            "season_fit": 0.92,
            "margin_rate": 0.48,
            "margin_pct": 0.48,
            "cost_krw": 41000,
            "supplier_id": "SUP-OEM-02",
        },
        {
            "item_id": "SKU-VALID-2",
            "in_stock": True,
            "is_recalled": False,
            "calibrated_ctr": 0.11,
            "season_fit": 0.88,
            "net_margin_krw": 32000,
        },
    ]
    slate = sanitize_recsys_slate(candidates, top_k=10)
    assert [row["item_id"] for row in slate] == ["SKU-VALID-1", "SKU-VALID-2"]
    for row in slate:
        assert set(row.keys()).isdisjoint(RECSYS_FORBIDDEN_PUBLIC_FIELDS)


def test_recsys_request_validation() -> None:
    req = RecSysRecommendRequest(user_id="CUST-0001", month=11, top_k=10, session_item_ids=("A", "B"))
    assert req.month == 11
    with pytest.raises(TrustBoundaryViolationError, match="month"):
        RecSysRecommendRequest(user_id="CUST-0001", month=13)
    with pytest.raises(TrustBoundaryViolationError, match="session_item_ids"):
        RecSysRecommendRequest(user_id="CUST-0001", session_item_ids=tuple(f"S{i}" for i in range(11)))


def test_recall_sync_event_invariants() -> None:
    evt = RecallSyncEvent(
        event_id="EVT-2026-01",
        sku_id="SKU-ELEC-001",
        event_type="RECALL_ACTIVATED",
        is_recalled=True,
        in_stock=False,
        event_version=2,
        occurred_at_ms=1766620800000,
        recall_notice_ref="okf_customer_bundle/notices/sku-elec-001-recall.md",
    )
    assert evt.is_recalled is True
    assert evt.ordering_key == "SKU-ELEC-001"

    with pytest.raises(TrustBoundaryViolationError, match="in_stock=True"):
        RecallSyncEvent(
            event_id="EVT-BAD-1",
            sku_id="SKU-ELEC-001",
            event_type="RECALL_ACTIVATED",
            is_recalled=True,
            in_stock=True,
            event_version=2,
            occurred_at_ms=1766620800000,
            recall_notice_ref="ref",
        )

    with pytest.raises(TrustBoundaryViolationError, match="recall_notice_ref"):
        RecallSyncEvent(
            event_id="EVT-BAD-2",
            sku_id="SKU-ELEC-001",
            event_type="RECALL_ACTIVATED",
            is_recalled=True,
            in_stock=False,
            event_version=2,
            occurred_at_ms=1766620800000,
            recall_notice_ref=None,
        )

    with pytest.raises(TrustBoundaryViolationError, match="event_version"):
        RecallSyncEvent(
            event_id="EVT-BAD-3",
            sku_id="SKU-ELEC-001",
            event_type="STOCKOUT_UPDATED",
            is_recalled=False,
            in_stock=False,
            event_version=0,
            occurred_at_ms=1766620800000,
        )


def test_terraform_least_privilege_and_balanced_braces() -> None:
    tf_dir = REPO_ROOT / "infra" / "terraform"
    tf_files = sorted(tf_dir.glob("*.tf"))
    assert len(tf_files) == 3

    forbidden = re.compile(r"(roles/owner|roles/editor|allUsers|0\.0\.0\.0/0)")
    for tf_file in tf_files:
        text = tf_file.read_text(encoding="utf-8")
        assert not forbidden.search(text), f"Overly permissive pattern in {tf_file.name}"
        assert text.count("{") == text.count("}"), f"Unbalanced braces in {tf_file.name}"

    main_tf = (tf_dir / "main.tf").read_text(encoding="utf-8")
    manifest = load_manifest()
    for sa in manifest["iam_service_accounts"]:
        assert sa["id"] in main_tf, f"IAM SA {sa['id']} missing from infra/terraform/main.tf"
    for required_token in (
        'dataset_id    = "AGENTS"',
        "roles/datastore.user",
        "roles/bigquery.jobUser",
        "google_secret_manager_secret_iam_member",
        "enable_message_ordering = true",
    ):
        assert required_token in main_tf, f"Required Terraform binding missing: {required_token}"
    assert "b2c_secret_accessor" not in main_tf, "B2C must use secret-scoped IAM, never project-wide secretAccessor"
