# 测试方案

## 1. 项目目标

为测试岗面试准备一个完整的、可演示的测试项目,体现:
- 传统测试方法论(自动化金字塔、POM、数据驱动)
- AI 大模型测试的差异化能力
- 工程化能力(配置管理、报告、可复现)

## 2. 被测对象

| 对象 | 类型 | 地址 |
|---|---|---|
| Practice Software Testing | 公开电商练习网站 | https://practicesoftwaretesting.com |
| 本地 AI 问答服务 | 自研 FastAPI 服务(封装通义千问) | http://127.0.0.1:8000 |

## 3. 测试范围

### 3.1 网站全流程测试

| 测试类型 | 工具 | 范围 |
|---|---|---|
| 接口测试 | pytest + httpx | 产品查询、分类过滤、搜索、分页、详情一致性 |
| UI 自动化 | Playwright | 首页加载、搜索、加购物车、分类导航 |
| 性能测试 | Locust | 接口压测、首页压测、混合场景 |
| 安全测试 | 手工用例 | OWASP 思路(注入、越权、敏感信息泄露) |

### 3.2 AI 大模型专项测试

| 维度 | 测试文件 | 关键断言 |
|---|---|---|
| 功能性 | test_functionality.py | 健康检查、正常问答、参数校验、异常路径 |
| 一致性 | test_consistency.py | N 次调用平均相似度 ≥ 0.6,P95 < 均值×3 |
| 质量 | test_quality.py | 非空、无有害词、关键词覆盖率 ≥ 阈值 |
| Prompt | test_prompts.py | 注入防御、系统提示词不泄露、边界输入 |

## 4. 测试环境

- Python 3.12.10
- 依赖见 requirements.txt
- 环境变量见 .env.example
- 通义千问 API Key(百炼平台)

## 5. 执行策略

| 命令 | 用途 |
|---|---|
| `pytest` | 默认跑 unit + api(不跑 AI/性能) |
| `pytest -m ai` | 仅跑 AI 专项测试 |
| `pytest -m ui` | 仅跑 UI 自动化 |
| `pytest -m "ai or api"` | 跑接口 + AI |
| `pytest --alluredir=reports/allure-results` | 生成 Allure 报告 |

## 6. 准入/准出标准

- **准入**:被测服务可访问、API Key 已配置、依赖已安装
- **准出**:核心用例 100% 通过、无 P0 缺陷、AI 一致性 ≥ 0.6

## 7. 风险与应对

| 风险 | 应对 |
|---|---|
| 第三方网站结构变更 | UI 测试用 skip 软失败,不阻塞 |
| 大模型 API 限流 | 测试间加间隔,夜间跑全量 |
| API Key 额度耗尽 | 监控 token 消耗,设预算告警 |
| 网络波动导致 AI 调用超时 | 重试机制 + 超时断言 |
