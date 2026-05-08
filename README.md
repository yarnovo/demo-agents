# demo-agents

cast 平台 **demo / 种子 agent 包** · 老板 5-9 拍。

## 是啥

7 个 agent yaml · 都是 cast 平台搭建初期为了验证 / 演示用的 demo agent · **不是 production 应该自动装的内容**。

| slug | 角色 | 用途 |
|---|---|---|
| `brand-akong`        | 阿空 (品牌门面) | 用户进 www.agentaily.com 第一个聊到的 agent · router |
| `cs-xiaoke`          | 小客 | 客服演示 |
| `design-xiaowang`    | 小王 | LOGO 设计 |
| `fitness-xiaojian`   | 小健 | 健身 / 营养指导 |
| `hongniang-xiaoqiao` | 小桥 | 红娘业务演示 |
| `hongniang-xiaoxi`   | 小喜 | 红娘业务演示 |
| `studio-xiaohua`     | 小华 | 工作室项目协作 |

## 跟 meta-hermes 的区别

| 维度 | `meta-hermes` | `demo-agents` (本仓) |
|---|---|---|
| 定位 | meta agent (阿空小造) **唯一的静态 hermes** · 平台核心 | demo / 种子数据 · 验证或演示用 |
| 是否默认装 | **prod 必装** (meta 是平台入口) | **prod 不装** (除非显式 opt-in) |
| 工具实现 | 含 `meta.create_agent` 等 meta-only tool 的 Python 实现 | 纯 yaml 包 (没 tool 实现 · 0 内部依赖) |
| 改动节奏 | 仅人设 / tool 升级时改 | 演示阶段频繁加 / 删 |

## 何时装

| 环境 | 装不装 | 怎么装 |
|---|---|---|
| **prod** | 默认 ✗ | 不要装 (cast-agents lifespan 不调) |
| **staging** | 默认 ✗ · 老板要看 demo 时 ✓ | env `CAST_INSTALL_DEMO_AGENTS=1` |
| **dev** | 默认 ✗ · 老板 / lead 想本地试 ✓ | `uv run python -m demo_agents` |

## 怎么用

### 方式 A · 后端 lifespan 自动 sync (cast-agents 启动时)

```python
import os
from demo_agents import sync_demo_agents

if os.environ.get("CAST_INSTALL_DEMO_AGENTS") == "1":
    result = sync_demo_agents(api_base_url="https://api.staging.cast.agentaily.com")
    print(f"[demo-agents] synced={len(result['synced'])} skipped={len(result['skipped'])}")
```

### 方式 B · 手动一键 sync (本地试)

```bash
uv pip install git+https://github.com/yarnovo/demo-agents.git@main
CAST_API_BASE_URL=https://api.staging.cast.agentaily.com \
  uv run python -m demo_agents
```

### 方式 C · 引 yaml 当数据用 (不入 cast-api)

```python
from demo_agents import iter_demo_yamls
for slug, data in iter_demo_yamls():
    print(slug, data["name"], data.get("metadata", {}).get("tagline"))
```

## 工程要求

- python>=3.13 · uv 管理
- **0 内部依赖** (除 pyyaml + httpx) · 故意不依赖 akong-* / cast-* · 防 demo 拉一堆运行时进 prod
- pytest 必过

## 上下游

见 [CONTRACTS.md](./CONTRACTS.md)。
