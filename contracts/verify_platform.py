"""Verify platform manifest integrity, trust-boundary contracts, and optional sibling repo parity."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from contracts.schemas import (
    B2E_CONFIDENTIAL_FIELDS,
    PUBLIC_PRODUCT_ALLOWLIST,
    RecallSyncEvent,
    RecSysRecommendRequest,
    TrustBoundaryViolationError,
    project_b2e_to_b2c,
    sanitize_recsys_slate,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = REPO_ROOT / "resources" / "platform_manifest.json"


def load_manifest(path: Path = MANIFEST_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def verify_manifest(manifest: dict[str, Any]) -> list[str]:
    errors: list[str] = []

    plane_ids = {p["id"] for p in manifest.get("planes", [])}
    if plane_ids != {"b2e", "b2c", "recsys"}:
        errors.append(f"Expected planes {{'b2e', 'b2c', 'recsys'}}, got {plane_ids}")

    if len(manifest.get("trust_boundaries", [])) != 4:
        errors.append(f"Expected 4 trust boundaries, got {len(manifest.get('trust_boundaries', []))}")

    if len(manifest.get("iam_service_accounts", [])) != 5:
        errors.append(f"Expected 5 IAM service accounts, got {len(manifest.get('iam_service_accounts', []))}")

    if len(manifest.get("gcp_services", [])) != 13:
        errors.append(f"Expected 13 GCP services, got {len(manifest.get('gcp_services', []))}")

    posts = manifest.get("blog_series", [])
    if len(posts) != 19:
        errors.append(f"Expected 19 blog posts across 3 series, got {len(posts)}")

    seen_urls: set[str] = set()
    for post in posts:
        url = post.get("url", "")
        if not url.startswith("https://haje.dev/"):
            errors.append(f"Invalid blog URL: {url}")
        if url in seen_urls:
            errors.append(f"Duplicate blog URL: {url}")
        seen_urls.add(url)
        if post.get("plane") not in plane_ids:
            errors.append(f"Post references unknown plane: {post}")

    for asset in (
        "docs/assets/01-vendor-neutral-unified-retail-ai-arch.svg",
        "docs/assets/02-google-cloud-unified-retail-ai-arch.svg",
    ):
        if not (REPO_ROOT / asset).is_file():
            errors.append(f"Missing required architecture asset: {asset}")

    return errors


def verify_runtime_contracts() -> list[str]:
    errors: list[str] = []

    # 1. Verify TB-2 B2E -> B2C projection strips all confidential fields
    sample_ledger = {
        "sku_id": "SKU-APPAREL-101",
        "product_name": "Merino Wool Knit",
        "category_l1": "Apparel",
        "list_price_krw": 89000,
        "cost_krw": 39000,
        "supplier_id": "SUP-OEM-01",
        "wholesale_margin_pct": 56.18,
        "internal_settlement_note": "Regular settlement",
        "warehouse_bin_code": "KR-ICN-A01",
        "vendor_rebate_rate": 0.04,
    }
    projected = project_b2e_to_b2c(sample_ledger)
    if set(projected.keys()) - PUBLIC_PRODUCT_ALLOWLIST:
        errors.append("TB-2 projected output contains non-allowlisted keys")
    if "cost_krw" in projected or "supplier_id" in projected:
        errors.append("TB-2 failed to strip confidential B2E keys")

    # 2. Verify TB-3 RecSys -> B2C strips margin_pct and blocks recalled/stockout items
    req = RecSysRecommendRequest(user_id="CUST-0001", month=10, top_k=5, session_item_ids=("SKU-1",))
    slate = sanitize_recsys_slate(
        [
            {"item_id": "SKU-RECALL", "in_stock": True, "is_recalled": True, "margin_pct": 0.45},
            {"item_id": "SKU-OOS", "in_stock": False, "is_recalled": False, "margin_pct": 0.50},
            {"item_id": "SKU-OK", "in_stock": True, "is_recalled": False, "margin_pct": 0.48, "calibrated_ctr": 0.12},
        ],
        top_k=req.top_k,
    )
    if len(slate) != 1 or slate[0]["item_id"] != "SKU-OK" or "margin_pct" in slate[0]:
        errors.append(f"TB-3 sanitization failed: {slate}")

    # 3. Verify RecallSyncEvent rejects recalled + in_stock=True
    try:
        RecallSyncEvent(
            event_id="EVT-1",
            sku_id="SKU-ELEC-001",
            event_type="RECALL_ACTIVATED",
            is_recalled=True,
            in_stock=True,
            event_version=1,
            occurred_at_ms=1766620800000,
            recall_notice_ref="OKF-RECALL-001",
        )
        errors.append("RecallSyncEvent failed to block recalled SKU with in_stock=True")
    except TrustBoundaryViolationError:
        pass

    return errors


def verify_sibling_parity(sandbox_root: Path, manifest: dict[str, Any] | None = None) -> list[str]:
    """Check parity against sibling checkouts (gougle-store, gougle-shop, gougle-style) when present."""
    errors: list[str] = []

    if manifest:
        for plane in manifest.get("planes", []):
            repo_dir = sandbox_root / plane["local_dir"]
            if repo_dir.is_dir():
                res = subprocess.run(
                    ["git", "-C", str(repo_dir), "rev-parse", "--short", "HEAD"],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                head = res.stdout.strip()
                if res.returncode == 0 and head != plane["pinned_commit"]:
                    errors.append(
                        f"Sibling {plane['local_dir']} HEAD={head} differs from manifest pinned_commit={plane['pinned_commit']}"
                    )

    shop_proj = sandbox_root / "gougle-shop" / "shop_data" / "projection.py"
    if shop_proj.is_file():
        src = shop_proj.read_text(encoding="utf-8")
        for var_name, expected in (
            ("PUBLIC_PRODUCT_ALLOWLIST", PUBLIC_PRODUCT_ALLOWLIST),
            ("B2E_CONFIDENTIAL_FIELDS", B2E_CONFIDENTIAL_FIELDS),
        ):
            m = re.search(rf"{var_name}.*?\{{(.*?)\}}", src, re.S)
            if not m:
                errors.append(f"Could not parse {var_name} from sibling gougle-shop")
            else:
                sibling_keys = set(re.findall(r'"([a-z0-9_]+)"', m.group(1)))
                if sibling_keys != set(expected):
                    errors.append(
                        f"{var_name} drift vs gougle-shop: diff={sibling_keys.symmetric_difference(expected)}"
                    )

    style_api = sandbox_root / "gougle-style" / "style_api" / "app.py"
    if style_api.is_file():
        src = style_api.read_text(encoding="utf-8")
        if '"/api/recommend"' not in src:
            errors.append("Expected POST /api/recommend route in sibling gougle-style/style_api/app.py")
        if '"margin_rate"' not in src:
            errors.append("Expected margin_rate field in sibling gougle-style/style_api/app.py")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Gougle Retail AI unified platform contracts.")
    parser.add_argument("--check-siblings", action="store_true", help="Also verify parity against sibling checkouts.")
    args = parser.parse_args()

    manifest = load_manifest()
    errors = verify_manifest(manifest) + verify_runtime_contracts()
    if args.check_siblings:
        errors.extend(verify_sibling_parity(REPO_ROOT.parent, manifest))

    if errors:
        for err in errors:
            print(f"[FAIL] {err}", file=sys.stderr)
        return 1

    print(
        f"[PASS] platform_manifest.json verified: "
        f"{len(manifest['planes'])} planes, "
        f"{len(manifest['trust_boundaries'])} trust boundaries, "
        f"{len(manifest['iam_service_accounts'])} IAM SAs, "
        f"{len(manifest['gcp_services'])} GCP services, "
        f"{len(manifest['blog_series'])} blog posts."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
