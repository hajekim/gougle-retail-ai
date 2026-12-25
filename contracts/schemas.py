"""Cross-plane trust-boundary schemas and fail-fast boundary validators.

Enforces three runtime contracts across the 3-plane Retail AI Platform:
- TB-2 (B2E -> B2C): 17-field public allowlist stripping confidential B2E ledger columns.
- TB-3 (RecSys -> B2C): Server-side margin optimization with zero margin/cost exposure and hard recall/stockout filtering.
- CDC Loop (B2E Ops -> B2C + RecSys): Validated recall/stockout propagation events.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

PUBLIC_PRODUCT_ALLOWLIST: frozenset[str] = frozenset(
    {
        "sku_id",
        "product_name",
        "category_l1",
        "category_l2",
        "list_price_krw",
        "price_version",
        "tags",
        "description",
        "specs_summary",
        "shipping_badge",
        "gift_wrapping_available",
        "monthly_sales_count",
        "rating_avg",
        "review_count",
        "is_recalled",
        "recall_notice_ref",
        "embedding_768",
    }
)

B2E_CONFIDENTIAL_FIELDS: frozenset[str] = frozenset(
    {
        "cost_krw",
        "supplier_id",
        "wholesale_margin_pct",
        "internal_settlement_note",
        "warehouse_bin_code",
        "vendor_rebate_rate",
    }
)

RECSYS_FORBIDDEN_PUBLIC_FIELDS: frozenset[str] = B2E_CONFIDENTIAL_FIELDS | frozenset(
    {
        "margin_rate",
        "margin_pct",
        "net_margin_krw",
        "wholesale_cost",
    }
)

B2E_LEAK_TEXT_PATTERN = re.compile(
    r"(cost_krw|supplier_id|sup-oem-\d+|정산\s*보류|매입\s*원가|공급가액\s*원가|wholesale_margin)",
    re.IGNORECASE,
)


class TrustBoundaryViolationError(ValueError):
    """Raised when a confidential field, leaked text token, or blocked SKU crosses a trust boundary."""


def _contains_b2e_leak(value: Any) -> bool:
    if isinstance(value, str):
        return bool(B2E_LEAK_TEXT_PATTERN.search(value))
    if isinstance(value, (list, tuple, set)):
        return any(_contains_b2e_leak(item) for item in value)
    if isinstance(value, dict):
        return any(_contains_b2e_leak(k) or _contains_b2e_leak(v) for k, v in value.items())
    return False


def project_b2e_to_b2c(ledger_row: dict[str, Any]) -> dict[str, Any]:
    """Project an upstream B2E ledger row to the 17-field B2C public schema (TB-2).

    Raises TrustBoundaryViolationError if required public keys are missing or if any
    projected string, list (e.g. tags), or nested value contains confidential B2E tokens.
    """
    missing = [k for k in ("sku_id", "product_name", "list_price_krw") if k not in ledger_row]
    if missing:
        raise TrustBoundaryViolationError(f"Missing required public catalog fields: {missing}")

    projected = {k: v for k, v in ledger_row.items() if k in PUBLIC_PRODUCT_ALLOWLIST}

    leaked_keys = set(projected.keys()) & B2E_CONFIDENTIAL_FIELDS
    if leaked_keys:
        raise TrustBoundaryViolationError(f"Confidential keys survived projection: {sorted(leaked_keys)}")

    for key, value in projected.items():
        if _contains_b2e_leak(value):
            raise TrustBoundaryViolationError(
                f"Confidential B2E token detected in public field '{key}' for sku_id={projected['sku_id']}"
            )
    return projected


@dataclass(frozen=True)
class RecSysRecommendRequest:
    """B2C Shopping Agent -> RecSys POST /api/recommend request contract."""

    user_id: str
    month: int = 10
    top_k: int = 10
    max_per_brand: int = 2
    min_cold_start_slots: int = 1
    session_item_ids: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not self.user_id.strip():
            raise TrustBoundaryViolationError("user_id must be non-empty")
        if not 1 <= self.month <= 12:
            raise TrustBoundaryViolationError(f"month must be in 1..12, got {self.month}")
        if not 1 <= self.top_k <= 30:
            raise TrustBoundaryViolationError(f"top_k must be in 1..30, got {self.top_k}")
        if len(self.session_item_ids) > 10:
            raise TrustBoundaryViolationError("session_item_ids exceeds max length 10")


def sanitize_recsys_slate(raw_candidates: list[dict[str, Any]], *, top_k: int = 10) -> list[dict[str, Any]]:
    """Enforce TB-3 on RecSys -> B2C output: drop recalled/stockout items and strip margin/cost fields."""
    public_slate: list[dict[str, Any]] = []
    for item in raw_candidates:
        if item.get("is_recalled", False) or not item.get("in_stock", True):
            continue
        cleaned = {k: v for k, v in item.items() if k not in RECSYS_FORBIDDEN_PUBLIC_FIELDS}
        for key, value in cleaned.items():
            if _contains_b2e_leak(value):
                raise TrustBoundaryViolationError(f"Confidential B2E token leaked in RecSys field '{key}'")
        public_slate.append(cleaned)
        if len(public_slate) >= top_k:
            break
    return public_slate


@dataclass(frozen=True)
class RecallSyncEvent:
    """Cross-plane CDC event emitted when B2E Ops flags a SKU recall or stockout."""

    event_id: str
    sku_id: str
    event_type: str
    is_recalled: bool
    in_stock: bool
    event_version: int
    occurred_at_ms: int
    recall_notice_ref: str | None = None

    @property
    def ordering_key(self) -> str:
        """Pub/Sub ordering key guaranteeing per-SKU monotonic delivery."""
        return self.sku_id

    def __post_init__(self) -> None:
        if self.event_type not in {"RECALL_ACTIVATED", "STOCKOUT_UPDATED", "RESTOCKED"}:
            raise TrustBoundaryViolationError(f"Unsupported event_type: {self.event_type}")
        if self.event_version < 1:
            raise TrustBoundaryViolationError(f"event_version must be >= 1, got {self.event_version}")
        if self.occurred_at_ms < 0:
            raise TrustBoundaryViolationError(f"occurred_at_ms must be >= 0, got {self.occurred_at_ms}")
        if self.is_recalled and not self.recall_notice_ref:
            raise TrustBoundaryViolationError("Recalled SKU event must include recall_notice_ref")
        if self.is_recalled and self.in_stock:
            raise TrustBoundaryViolationError("Recalled SKU cannot be marked in_stock=True for B2C/RecSys serving")
