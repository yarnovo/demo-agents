"""demo-agents · cast 平台 demo / 种子 agent yaml 包 · 老板 5-9 拍。

公开:
  - sync_demo_agents(api_base_url, ...)  把 agents/*.yaml 灌进 cast-api `agents` 表
  - iter_demo_yamls()                    遍历 7 个 yaml (slug, dict) tuple
  - DEMO_AGENTS_DIR                      agents/ 真源路径常量

故意不依赖 akong-* / cast-* runtime · 防 demo 把一堆 runtime 拖进 prod。
"""

from __future__ import annotations

import json
from importlib.resources import files
from pathlib import Path
from typing import Any, Iterator

import httpx
import yaml


DEFAULT_DEMO_OWNER_ID = "u_system"
DEFAULT_API_BASE_URL = "https://api.cast.agentaily.com"


def _resolve_agents_dir() -> Path:
    """agents/ 真源解析顺序:
      1. 包内资源 (importlib.resources · wheel 安装路径)
      2. 仓根 agents/ (源码 / dev / sibling 布局)
    """
    try:
        pkg_root = files(__package__)
        cand = Path(str(pkg_root / "agents"))
        if cand.exists():
            return cand
    except Exception:  # noqa: BLE001
        pass

    # dev / 仓内: 包目录 src/demo_agents/__init__.py · 上 3 级到仓根
    repo_root = Path(__file__).resolve().parents[2]
    return repo_root / "agents"


DEMO_AGENTS_DIR: Path = _resolve_agents_dir()


def iter_demo_yamls(agents_dir: Path | None = None) -> Iterator[tuple[str, dict[str, Any]]]:
    """遍历 agents/*.yaml · 返 (slug, parsed dict) · 不调 HTTP"""
    d = Path(agents_dir) if agents_dir is not None else DEMO_AGENTS_DIR
    for path in sorted(d.glob("*.yaml")):
        with path.open(encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        slug = data.get("slug") or path.stem
        yield slug, data


def _yaml_to_agent_body(data: dict[str, Any]) -> dict[str, Any]:
    """yaml dict → cast-api AgentCreate body (跟 cast-agents.builtin_sync 同形)"""
    metadata = dict(data.get("metadata") or {})
    rules = data.get("rules")
    if "skills" in data:
        metadata["skills"] = list(data.get("skills") or [])
    return {
        "name": data["name"],
        "tagline": metadata.get("tagline", ""),
        "soul": data.get("soul", ""),
        "playbook": data.get("playbook", ""),
        "style": data.get("style", ""),
        "expertise": metadata.get("tagline", ""),
        "avatar": metadata.get("avatar", ""),
        "role": data.get("role", "normal"),
        "rules_json": json.dumps(rules, ensure_ascii=False) if rules else None,
        "metadata_json": json.dumps(metadata, ensure_ascii=False) if metadata else None,
    }


def _id_override(slug: str) -> str:
    """跟历史 cast-builtin-agents 一致 · ag_builtin_<slug> · 数据 backward-compatible"""
    return f"ag_builtin_{slug}"


def sync_demo_agents(
    api_base_url: str,
    *,
    agents_dir: Path | None = None,
    owner_id: str = DEFAULT_DEMO_OWNER_ID,
    timeout: float = 10.0,
) -> dict[str, Any]:
    """扫 agents/*.yaml · POST cast-api 灌入 · idempotent。

    Args:
        api_base_url: cast-api endpoint
        agents_dir:   覆盖默认 agents/ 路径 (测试用)
        owner_id:     demo agent owner · 默认 u_system
        timeout:      httpx timeout

    Returns:
        {"synced": [agent_id], "skipped": [agent_id], "errors": [(slug, err)]}

        synced  · 本次新建
        skipped · 已存在 (200/409)
        errors  · 任何失败 (不抛 · lifespan 不能 crash)
    """
    result: dict[str, Any] = {"synced": [], "skipped": [], "errors": []}
    d = Path(agents_dir) if agents_dir is not None else DEMO_AGENTS_DIR

    if not d.exists():
        result["errors"].append(("__dir__", f"agents dir not found: {d}"))
        return result

    yaml_files = sorted(d.glob("*.yaml"))
    if not yaml_files:
        return result

    with httpx.Client(base_url=api_base_url, timeout=timeout, trust_env=False) as client:
        for path in yaml_files:
            slug = path.stem
            try:
                with path.open(encoding="utf-8") as f:
                    data = yaml.safe_load(f) or {}
                if not data.get("slug"):
                    result["errors"].append((slug, "missing slug field"))
                    continue
                yaml_slug = data["slug"]
                agent_id = _id_override(yaml_slug)
                body = _yaml_to_agent_body(data)
                r = client.post(
                    f"/api/agents?owner_id={owner_id}&id_override={agent_id}",
                    json=body,
                )
                if r.status_code == 201:
                    result["synced"].append(agent_id)
                elif r.status_code in (200, 409):
                    result["skipped"].append(agent_id)
                else:
                    result["errors"].append(
                        (yaml_slug, f"unexpected {r.status_code}: {r.text[:200]}")
                    )
            except Exception as e:  # noqa: BLE001
                result["errors"].append((slug, f"{type(e).__name__}: {e}"))

    return result


__all__ = [
    "DEFAULT_DEMO_OWNER_ID",
    "DEFAULT_API_BASE_URL",
    "DEMO_AGENTS_DIR",
    "iter_demo_yamls",
    "sync_demo_agents",
]
