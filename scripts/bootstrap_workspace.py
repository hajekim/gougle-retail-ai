"""Workspace bootstrapper for the 3-plane Gougle Retail AI Platform.

Links existing sibling checkouts (../gougle-store, ../gougle-shop, ../gougle-style)
or clones them from GitHub into ./repos/ without duplicating source trees.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = REPO_ROOT / "resources" / "platform_manifest.json"
REPOS_DIR = REPO_ROOT / "repos"


def _load_planes() -> list[dict[str, Any]]:
    data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return list(data["planes"])


def _git_head_short(path: Path) -> str:
    res = subprocess.run(
        ["git", "-C", str(path), "rev-parse", "--short", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    )
    return res.stdout.strip() if res.returncode == 0 else "unknown"


def cmd_status() -> int:
    planes = _load_planes()
    for plane in planes:
        name = plane["local_dir"]
        pinned = plane["pinned_commit"]
        linked = REPOS_DIR / name
        sibling = REPO_ROOT.parent / name
        if linked.exists():
            head = _git_head_short(linked)
            print(f"[OK] {plane['id']:6s} | {name:12s} | repos/{name} (HEAD={head}, pinned={pinned})")
        elif sibling.exists():
            head = _git_head_short(sibling)
            print(f"[SIBLING] {plane['id']:6s} | {name:12s} | ../{name} (HEAD={head}, pinned={pinned})")
        else:
            print(f"[MISSING] {plane['id']:6s} | {name:12s} | run `bootstrap_workspace.py clone`")
    return 0


def cmd_link() -> int:
    REPOS_DIR.mkdir(parents=True, exist_ok=True)
    missing = 0
    for plane in _load_planes():
        name = plane["local_dir"]
        sibling = REPO_ROOT.parent / name
        target = REPOS_DIR / name
        if target.exists() or target.is_symlink():
            print(f"[SKIP] repos/{name} already exists")
            continue
        if not sibling.is_dir():
            print(f"[WARN] Sibling not found: {sibling}", file=sys.stderr)
            missing += 1
            continue
        target.symlink_to(sibling)
        print(f"[LINKED] repos/{name} -> {sibling}")
    return 1 if missing else 0


def cmd_clone() -> int:
    REPOS_DIR.mkdir(parents=True, exist_ok=True)
    for plane in _load_planes():
        name = plane["local_dir"]
        target = REPOS_DIR / name
        if target.exists():
            print(f"[SKIP] repos/{name} already exists")
            continue
        url = f"{plane['repo']}.git"
        print(f"[CLONE] {url} -> {target}")
        subprocess.run(["git", "clone", url, str(target)], check=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Bootstrap Gougle Retail AI companion repositories.")
    parser.add_argument("action", choices=["status", "link", "clone"], help="Action to execute.")
    args = parser.parse_args()

    if args.action == "status":
        return cmd_status()
    if args.action == "link":
        return cmd_link()
    return cmd_clone()


if __name__ == "__main__":
    raise SystemExit(main())
