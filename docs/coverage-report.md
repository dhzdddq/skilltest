# 单元测试覆盖率报告

**生成时间**: 2026-08-05
**测试工具**: pytest 8.3.3 + pytest-cov 7.1.0 + coverage 7.15.3
**被测代码目录**: `target_app/`
**测试代码目录**: `tests/`

---

## 1. 总体覆盖率

| 模块 | 语句数 | 未覆盖 | 分支数 | 部分覆盖 | 覆盖率 | 状态 |
|---|---|---|---|---|---|---|
| `target_app/__init__.py` | 0 | 0 | 0 | 0 | **100%** | ✅ |
| `target_app/prompts.py` | 8 | 0 | 0 | 0 | **100%** | ✅ |
| `target_app/app.py` | 54 | 54 | 4 | 0 | **0%** | ⚠️ |
| `target_app/config.py` | 11 | 11 | 0 | 0 | **0%** | ⚠️ |
| **合计** | **73** | **65** | **4** | **0** | **10%** | — |

> HTML 详细报告: `reports/coverage/index.html`(可用浏览器打开查看逐行高亮)

---

## 2. 关键发现:为什么 app.py 显示 0%?

### 现象

`app.py` 有 54 条语句、4 个分支,覆盖率显示 **0%**。但 AI 功能性测试(14 个用例)明明调用了 `/api/health` 和 `/api/chat` 接口且全部通过。

### 根因分析

这是**测试金字塔不同层级的覆盖盲区**:

```
当前 AI 测试架构:
┌─────────────────────┐     HTTP      ┌─────────────────────┐
│  tests/ai_eval/     │  ────────►    │  uvicorn 进程        │
│  (pytest 进程)      │  ◄────────    │  (运行 app.py)       │
│                     │   HTTP 响应   │                     │
│  coverage 统计这里  │               │  coverage 统计不到   │
└─────────────────────┘               └─────────────────────┘
```

- `tests/ai_eval/` 通过 **httpx 发起 HTTP 请求**调用 AI 服务
- AI 服务运行在**独立的 uvicorn 进程**中
- coverage 工具只能统计**当前 pytest 进程**内执行的代码
- 因此 app.py 在 uvicorn 进程中的执行**不会被 coverage 捕获**

### 这是问题吗?

**不完全是**。这反映了真实测试场景的分层:

| 测试层级 | 能否统计 coverage | 价值 |
|---|---|---|
| 单元测试(直接 import) | ✅ 能 | 代码逻辑正确性 |
| 集成测试(TestClient) | ✅ 能 | 模块协作正确性 |
| 端到端测试(HTTP 调用) | ❌ 不能 | 业务流程正确性 |

当前 AI 测试属于**端到端测试**,虽然 coverage 统计不到,但它们验证了完整的业务流程(包括网络、服务启动、真实大模型调用),价值不可替代。

---

## 3. 未覆盖分支详细清单

### 3.1 `target_app/app.py`(0% 覆盖,54 语句 + 4 分支)

| 行号 | 代码 | 分支类型 | 说明 |
|---|---|---|---|
| 8-18 | import 与日志配置 | 语句 | 模块加载时执行 |
| 20-24 | `app = FastAPI(...)` | 语句 | 应用实例化 |
| 27-31 | `ChatRequest` 模型定义 | 语句 | 请求体定义 |
| 34-40 | `ChatResponse` 模型定义 | 语句 | 响应体定义 |
| 43-50 | `health()` 健康检查 | 函数 | **可通过 TestClient 覆盖** |
| 53-63 | `chat()` 函数签名 + Key 校验 | 函数+分支 | **分支:Key 未配置 → 500** |
| 66-74 | 构造请求头与 payload | 语句 | 正常路径 |
| 77-83 | 调用大模型(try) | 语句 | 正常路径 |
| **84-86** | `except TimeoutException` | **异常分支** | **分支:超时 → 504** |
| **87-89** | `except HTTPStatusError` | **异常分支** | **分支:上游错误 → 502** |
| **90-92** | `except Exception` | **异常分支** | **分支:未知异常 → 500** |
| 94-100 | 解析响应(try/except) | 分支 | **分支:格式异常 → 502** |
| 102-111 | 日志与返回 | 语句 | 正常路径 |
| 114-121 | `if __name__ == "__main__"` | 分支 | 仅直接运行时执行 |

#### 重点未覆盖分支(面试讲点)

| 分支 | 触发条件 | 业务意义 | 测试策略 |
|---|---|---|---|
| Key 未配置(63-64) | `DASHSCOPE_API_KEY` 为空 | 部署时漏配 | 单元测试 mock settings |
| 超时(84-86) | 大模型响应 > 60s | 网络抖动/模型过载 | mock httpx 抛 TimeoutException |
| 上游错误(87-89) | 大模型返回 4xx/5xx | API 限流/Key 失效 | mock httpx 抛 HTTPStatusError |
| 未知异常(90-92) | 网络断开等 | 容错兜底 | mock httpx 抛 ConnectionError |
| 响应格式异常(99-100) | 大模型返回非预期 JSON | 上游接口变更 | mock resp.json 返回异常结构 |

### 3.2 `target_app/config.py`(0% 覆盖,11 语句)

| 行号 | 代码 | 说明 |
|---|---|---|
| 7-11 | import + `load_dotenv()` | 模块加载 |
| 14-32 | `Settings` 类定义 | 配置读取 |
| 35 | `settings = Settings()` | 实例化 |

**未覆盖原因**:同 app.py,在独立进程中执行。

**测试策略**:可用单元测试直接 import `settings` 验证配置值正确性。

### 3.3 `target_app/prompts.py`(100% 覆盖) ✅

已被 `tests/unit/test_prompts_unit.py` 完全覆盖,包括:
- `build_messages()` 的 default/concise/detailed/friendly 四种风格
- 未知 style 的 fallback 分支
- `SYSTEM_PROMPT` 非空校验
- `PROMPT_VARIANTS` 去重校验

---

## 4. 改进方案

### 方案 A:引入 FastAPI TestClient(推荐,提升覆盖率最有效)

用 `fastapi.testclient.TestClient` 在**同一进程内**调用 app,coverage 可统计。

**预期效果**:app.py 覆盖率从 0% 提升到 ~70%(正常路径全部覆盖)

**示例代码**:
```python
# tests/unit/test_app_unit.py
from fastapi.testclient import TestClient
from target_app.app import app

client = TestClient(app)

def test_health():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
```

### 方案 B:Mock 异常分支(覆盖错误处理路径)

用 `unittest.mock.patch` 模拟 httpx 异常,覆盖 4 个异常分支:

```python
from unittest.mock import patch, AsyncMock
import httpx

@patch("target_app.app.httpx.AsyncClient")
async def test_chat_timeout(mock_client):
    mock_client.return_value.__aenter__.return_value.post = AsyncMock(
        side_effect=httpx.TimeoutException("timeout")
    )
    resp = client.post("/api/chat", json={"question": "test"})
    assert resp.status_code == 504
```

**预期效果**:app.py 覆盖率提升到 ~95%(异常分支全覆盖)

### 方案 C:多进程 coverage 合并(针对端到端测试)

在 uvicorn 启动时加 `--cov` 参数,运行后合并 coverage 数据:

```bash
coverage run -m uvicorn target_app.app:app --port 8000  # 服务进程
coverage run -m pytest tests/ai_eval/                    # 测试进程
coverage combine                                         # 合并
coverage report                                          # 汇总
```

**预期效果**:端到端测试的覆盖也能被统计,app.py 覆盖率反映真实情况。

---

## 5. 改进优先级建议

| 优先级 | 方案 | 收益 | 成本 |
|---|---|---|---|
| P0 | 方案 A:TestClient 测正常路径 | app.py 0% → 70% | 低,新增 1 个测试文件 |
| P1 | 方案 B:Mock 异常分支 | app.py 70% → 95% | 中,需写 mock 代码 |
| P2 | 方案 C:多进程 coverage 合并 | 端到端覆盖可视化 | 中,需改启动脚本 |

---

## 6. 面试讲解要点

### 被问"你的项目覆盖率多少?"时怎么答

> "项目分两层统计覆盖率。纯函数模块如 prompts.py 达到 100% 覆盖。但 AI 服务的 app.py 由于采用端到端测试架构(通过 HTTP 调用独立服务进程),coverage 工具无法跨进程统计,显示 0%。我分析过原因,并制定了改进方案:引入 FastAPI TestClient 做进程内集成测试,预期可将 app.py 覆盖率提升到 95% 以上,同时保留端到端测试验证真实业务流程。"

### 被追问"为什么不直接用 TestClient?"时怎么答

> "端到端测试和进程内测试各有价值。端到端测试验证了真实网络栈、服务启动、真实大模型调用,这是 TestClient 模拟不出来的。正确的做法是**两层都有**:TestClient 覆盖代码分支(含异常分支 mock),端到端测试覆盖业务流程。这是一个测试金字塔的实践案例。"

### 被问"异常分支怎么测?"时怎么答

> "app.py 有 4 个异常分支:超时、上游错误、未知异常、响应格式异常。这些在真实环境很难触发,我用 unittest.mock.patch 模拟 httpx 抛出不同异常,验证服务返回正确的错误码(504/502/500)。这是异常注入测试的典型实践。"

---

## 7. 附录:复现命令

```bash
# 终端覆盖率报告
venv\Scripts\python.exe -m pytest tests/unit/ tests/api/ tests/ai_eval/test_functionality.py \
    --cov=target_app --cov-report=term-missing --cov-branch --override-ini="addopts="

# HTML 详细报告(浏览器打开 reports/coverage/index.html)
venv\Scripts\python.exe -m pytest tests/unit/ tests/api/ tests/ai_eval/test_functionality.py \
    --cov=target_app --cov-report=html:reports/coverage --cov-branch --override-ini="addopts="
```
