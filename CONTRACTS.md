# demo-agents · 上下游契约

本仓 = cast 平台 demo / 种子 agent yaml 包 · **0 内部依赖** (除 pyyaml + httpx)。

## 1. 上游 (本仓 import / 调)

| 上游 | 协议 | 本仓依赖点 | 改这里影响本仓 |
|---|---|---|---|
| `cast-api` (https://api.cast.agentaily.com / staging.) | HTTP | `POST /api/agents?owner_id=&id_override=ag_builtin_<slug>` (sync_demo_agents 用) | endpoint 删 / shape 改 → 本仓 `__init__.py:sync_demo_agents` 同步改 |

**故意不依赖** `akong-*` / `cast-platform-tools` / `meta-hermes`:
- demo 是种子数据 · 不该把 runtime / tool registry 拖进来
- 引 demo-agents 进 cast-agents 不会引发依赖爆炸

## 2. 下游 (调本仓的)

| 下游 | 调本仓哪个 | 注意 |
|---|---|---|
| `cast-agents` (FC v3 后端) | env `CAST_INSTALL_DEMO_AGENTS=1` 时 lifespan 调 `sync_demo_agents()` | env 默认空 · prod 默认不装 |

## 3. 对外承诺 (Python API shape)

```python
sync_demo_agents(api_base_url: str, *, owner_id: str = "u_system", timeout: float = 10.0) -> dict
  # 扫 agents/*.yaml · POST cast-api 灌入 · idempotent
  # 返 {"synced": [...], "skipped": [...], "errors": [...]}

iter_demo_yamls() -> Iterator[tuple[str, dict]]
  # 列 7 个 yaml (slug, parsed dict) · 不调 HTTP

DEMO_AGENTS_DIR: Path           # agents/ 路径常量
```

CLI 入口:

```bash
python -m demo_agents
# 等价于 sync_demo_agents(env CAST_API_BASE_URL or default prod)
```

## 4. 资源标识

| 资源 | 真值 | 哪里硬编码 |
|---|---|---|
| 7 个 demo agent ID | `ag_builtin_<slug>` (跟历史 cast-builtin-agents 一致 · 数据 backward-compatible) | `__init__.py:_id_override` |
| owner | `u_system` | `__init__.py:DEFAULT_DEMO_OWNER_ID` |

## 5. 改本仓后扫这条

- 加 / 删 / 改 yaml → 自动 by glob · 不需改代码
- 改 yaml schema → 跟 cast-agents.builtin_sync.\_agent_body 同步
- 改 `sync_demo_agents` 行为 → cast-agents `lifespan` 调用点 + README env flag 文档同步
