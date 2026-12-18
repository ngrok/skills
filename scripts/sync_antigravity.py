#!/usr/bin/env python3
"""Copy skills/ into the Google Antigravity plugin at antigravity/skills/.

    python3 scripts/sync_antigravity.py           # rewrite antigravity/skills/
    python3 scripts/sync_antigravity.py --check   # exit 1 if it is out of date

Why a copy: the Antigravity plugin has to live in its own folder, because
`agy plugin validate --strict` fails on the Claude Code `.mcp.json` at the
repo root, and `agy plugin install` refuses a symlink that points outside the
plugin folder. skills/ stays the only place to edit; validate.py runs the
check on every PR.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "skills"
DST = ROOT / "antigravity" / "skills"
IGNORE = {"__pycache__", ".DS_Store"}


def files(base: Path) -> dict[str, bytes]:
    if not base.is_dir() or base.is_symlink():
        return {}
    return {
        str(p.relative_to(base)): p.read_bytes()
        for p in sorted(base.rglob("*"))
        if p.is_file() and not IGNORE & set(p.relative_to(base).parts)
    }


def diff() -> list[str]:
    src, dst = files(SRC), files(DST)
    return sorted(k for k in src.keys() | dst.keys() if src.get(k) != dst.get(k))


def sync() -> None:
    if DST.is_symlink() or DST.is_file():
        DST.unlink()
    elif DST.exists():
        shutil.rmtree(DST)
    shutil.copytree(SRC, DST, ignore=shutil.ignore_patterns(*IGNORE))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="fail if antigravity/skills/ differs from skills/")
    args = ap.parse_args()
    if args.check:
        stale = diff()
        for path in stale:
            print(f"antigravity/skills/{path} differs from skills/{path}", file=sys.stderr)
        if stale:
            print("run: python3 scripts/sync_antigravity.py", file=sys.stderr)
        return 1 if stale else 0
    sync()
    return 0


if __name__ == "__main__":
    sys.exit(main())
