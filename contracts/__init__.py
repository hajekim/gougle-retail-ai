"""Executable cross-plane trust-boundary contracts for Gougle Retail AI Platform."""

from contracts.schemas import (
    B2E_CONFIDENTIAL_FIELDS,
    B2E_LEAK_TEXT_PATTERN,
    PUBLIC_PRODUCT_ALLOWLIST,
    RECSYS_FORBIDDEN_PUBLIC_FIELDS,
    RecallSyncEvent,
    RecSysRecommendRequest,
    TrustBoundaryViolationError,
    project_b2e_to_b2c,
    sanitize_recsys_slate,
)

__all__ = [
    "B2E_CONFIDENTIAL_FIELDS",
    "B2E_LEAK_TEXT_PATTERN",
    "PUBLIC_PRODUCT_ALLOWLIST",
    "RECSYS_FORBIDDEN_PUBLIC_FIELDS",
    "RecallSyncEvent",
    "RecSysRecommendRequest",
    "TrustBoundaryViolationError",
    "project_b2e_to_b2c",
    "sanitize_recsys_slate",
]
