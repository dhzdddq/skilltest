---
name: "qa-interview-project"
description: "搭建一个面试可展示的测试岗完整项目:网站全流程测试 + AI 大模型接入测试。Invoke when user wants to prepare a QA interview project, scaffold a testing portfolio, or demonstrate testing skills for job interviews."
---

# QA 面试项目搭建 Skill

## 用途

为测试岗求职者快速搭建一个**可在面试中讲述和演示**的完整测试项目,具备差异化亮点。

## 项目定位

- **被测对象 1**:公开练习网站 Practice Software Testing(https://practicesoftwaretesting.com)—— 做网站全流程测试
- **被测对象 2**:本地 FastAPI 服务封装通义千问(智能问答助手)—— 做 AI 大模型专项测试
- **测试栈**:Python + pytest + Playwright + Locust + Allure

## 项目目录结构

```
skilltest/
├── .trae/skills/qa-interview-project/SKILL.md   # 本 skill 文件
├── target-app/                                   # 本地被测 AI 服务
│   ├── app.py                                    # FastAPI 入口(通义千问智能问答)
│   ├── config.py                                 # 读取 .env 中的 API Key
│   └── prompts.py                                # 提示词模板
├── tests/
│   ├── conftest.py                               # 公共 fixture
│   ├── unit/                                     # 单元测试
│   ├── api/                                      # 接口测试(被测网站 + 本地 AI 服务)
│   ├── ui/                                       # UI 自动化(Playwright)
│   ├── performance/                              # 性能测试(Locust)
│   └── ai_eval/                                  # AI 大模型专项测试(亮点)
│       ├── test_functionality.py                 # 功能性:正常调用、超时、异常输入
│       ├── test_consistency.py                   # 一致性:同输入多次调用的结果波动
│       ├── test_quality.py                       # 响应质量:准确性、相关性、有害性
│       └── eval_prompts.py                       # Prompt 模板对比与边界测试
├── reports/                                      # Allure 报告输出
├── docs/
│   ├── test-plan.md                              # 测试方案
│   ├── test-cases.md                             # 用例设计
│   └── interview-narrative.md                    # 面试讲解话术(项目亮点/难点/指标)
├── requirements.txt                              # 依赖清单
├── .env.example                                  # 环境变量模板(Key 不入版本库)
├── .gitignore                                    # 排除 .env / reports / __pycache__ 等
└── README.md                                     # 项目说明
```

## 测试覆盖范围

### 网站全流程测试(针对 Practice Software Testing)

| 层级 | 工具 | 面试讲点 |
|---|---|---|
| 接口测试 | pytest + requests | 参数化、数据驱动、Swagger 文档对齐 |
| UI 自动化 | Playwright | POM 模式、跨浏览器、等待策略 |
| 性能测试 | Locust | TPS、压测场景设计、瓶颈定位 |
| 安全测试 | 手工用例 + Bandit | OWASP Top 10 思路 |
| Bug 报告 | Markdown 模板 | 复现步骤、严重等级、截图 |

### AI 大模型专项测试(亮点)

1. **功能性测试**:大模型 API 调用是否正常(超时、限流、异常输入、空输入)
2. **提示词测试**:不同 prompt 模板的稳定性、prompt 注入防御
3. **响应质量评测**:准确性、相关性、有害性(规则打分 + 人工标注 baseline)
4. **一致性测试**:相同输入 N 次调用的结果波动、语义相似度
5. **回归测试**:模型升级后用 baseline 对比
6. **指标采集**:延迟 P50/P95/P99、token 消耗、单次调用成本

## 执行命令(项目完成后)

```bash
# 启动本地 AI 服务
uvicorn target-app.app:app --reload --port 8000

# 跑全部测试
pytest

# 仅跑 AI 专项测试
pytest tests/ai_eval/ -v

# 跑 UI 测试(需先安装 Playwright 浏览器)
playwright install
pytest tests/ui/

# 性能压测
locust -f tests/performance/locustfile.py --headless -u 10 -r 2 --run-time 30s

# 生成 Allure 报告
pytest --alluredir=reports/allure-results
allure serve reports/allure-results
```

## 面试讲解要点(docs/interview-narrative.md)

1. **项目背景**:为什么选这个被测对象、为什么加 AI 测试
2. **测试策略**:自动化金字塔如何落地、为什么这么分层
3. **技术选型理由**:为什么用 pytest 不用 unittest、为什么 Playwright 不用 Selenium
4. **亮点 - AI 测试**:如何评测大模型质量、如何量化"一致性"、prompt 工程实践
5. **难点与解决**:大模型响应不稳定如何断言、token 成本控制、测试数据管理
6. **数据指标**:用例数、覆盖率、TPS、AI 响应 P95 延迟、一致性得分

## 触发场景示例

- 用户说"我想做一个测试岗面试项目"
- 用户说"帮我搭一个能展示测试能力的项目"
- 用户说"我面试要讲一个测试项目,怎么准备"
- 用户说"AI 大模型的测试怎么做"
- 用户说"生成 qa-interview-project"
