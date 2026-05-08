"""demo-agents sync · mock cast-api 测。"""

from __future__ import annotations

from typing import Any

import httpx
import pytest

import demo_agents
from demo_agents import (
    DEMO_AGENTS_DIR,
    iter_demo_yamls,
    sync_demo_agents,
)


# ---------- 1. agents/ 真源 ----------


def test_agents_dir_exists() -> None:
    assert DEMO_AGENTS_DIR.exists()
    assert DEMO_AGENTS_DIR.is_dir()


def test_seven_demo_yamls_present() -> None:
    yamls = list(DEMO_AGENTS_DIR.glob("*.yaml"))
    assert len(yamls) == 7
    expected_slugs = {
        "brand-akong",
        "cs-xiaoke",
        "design-xiaowang",
        "fitness-xiaojian",
        "hongniang-xiaoqiao",
        "hongniang-xiaoxi",
        "studio-xiaohua",
    }
    found = {p.stem for p in yamls}
    assert found == expected_slugs


def test_iter_demo_yamls_returns_dicts_with_required_fields() -> None:
    pairs = list(iter_demo_yamls())
    assert len(pairs) == 7
    for slug, data in pairs:
        assert isinstance(data, dict)
        assert data["slug"] == slug
        assert "name" in data
        assert "soul" in data or "playbook" in data  # 至少有一个核心字段
        # demo agent 不该是 meta role (那个走 meta-hermes)
        assert data.get("role") != "meta"


# ---------- 2. sync_demo_agents · mock cast-api ----------


def test_sync_demo_agents_posts_each_yaml(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[str] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(str(req.url))
        return httpx.Response(201, json={"id": "ag_x"})

    transport = httpx.MockTransport(handler)
    real_client = httpx.Client

    def _patched(*args: Any, **kwargs: Any) -> httpx.Client:
        kwargs["transport"] = transport
        return real_client(*args, **kwargs)

    monkeypatch.setattr(httpx, "Client", _patched)

    result = sync_demo_agents("http://test")
    assert len(seen) == 7
    assert len(result["synced"]) == 7
    assert len(result["skipped"]) == 0
    assert len(result["errors"]) == 0
    # 每条都带 id_override=ag_builtin_<slug> + owner_id=u_system
    for url in seen:
        assert "id_override=ag_builtin_" in url
        assert "owner_id=u_system" in url


def test_sync_demo_agents_treats_409_as_skipped(monkeypatch: pytest.MonkeyPatch) -> None:
    transport = httpx.MockTransport(
        lambda req: httpx.Response(409, json={"detail": "exists"})
    )
    real_client = httpx.Client

    def _patched(*args: Any, **kwargs: Any) -> httpx.Client:
        kwargs["transport"] = transport
        return real_client(*args, **kwargs)

    monkeypatch.setattr(httpx, "Client", _patched)

    result = sync_demo_agents("http://test")
    assert len(result["synced"]) == 0
    assert len(result["skipped"]) == 7
    assert len(result["errors"]) == 0


def test_sync_demo_agents_records_5xx_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    transport = httpx.MockTransport(
        lambda req: httpx.Response(500, text="boom")
    )
    real_client = httpx.Client

    def _patched(*args: Any, **kwargs: Any) -> httpx.Client:
        kwargs["transport"] = transport
        return real_client(*args, **kwargs)

    monkeypatch.setattr(httpx, "Client", _patched)

    result = sync_demo_agents("http://test")
    assert len(result["errors"]) == 7
    # error tuple shape (slug, msg)
    for slug, msg in result["errors"]:
        assert "500" in msg


def test_sync_demo_agents_missing_dir_returns_error() -> None:
    from pathlib import Path
    result = sync_demo_agents("http://test", agents_dir=Path("/no/such/dir"))
    assert len(result["errors"]) == 1
    assert result["errors"][0][0] == "__dir__"


# ---------- 3. id_override 跟历史 cast-builtin-agents 一致 ----------


def test_id_override_matches_legacy_format() -> None:
    """ag_builtin_<slug> · 跟老 cast-agents.builtin_sync.sync_one 一致 · 数据 backward-compatible"""
    from demo_agents import _id_override
    assert _id_override("brand-akong") == "ag_builtin_brand-akong"
    assert _id_override("studio-xiaohua") == "ag_builtin_studio-xiaohua"
