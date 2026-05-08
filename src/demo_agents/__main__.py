"""CLI 入口 · uv run python -m demo_agents [--api-base URL]

老板 / lead 想本地一键 sync demo · 不写代码。
"""

from __future__ import annotations

import os
import sys

from . import DEFAULT_API_BASE_URL, sync_demo_agents


def main() -> int:
    api_base = (
        os.environ.get("CAST_API_BASE_URL")
        or os.environ.get("API_BASE_URL")
        or DEFAULT_API_BASE_URL
    )
    print(f"[demo-agents] sync target: {api_base}")
    result = sync_demo_agents(api_base)
    print(
        f"[demo-agents] synced={len(result['synced'])} "
        f"skipped={len(result['skipped'])} errors={len(result['errors'])}"
    )
    if result["synced"]:
        print(f"[demo-agents] synced: {result['synced']}")
    if result["skipped"]:
        print(f"[demo-agents] skipped: {result['skipped']}")
    if result["errors"]:
        for slug, err in result["errors"]:
            print(f"[demo-agents] error {slug}: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
