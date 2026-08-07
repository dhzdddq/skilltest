# 测试岗面试项目

> 96 个自动化测试用例全部通过 | AI 测试 + 网站全流程测试 + CI/CD

## 项目简介

面向 2026 年测试岗求职的完整项目,覆盖测试金字塔全层,重点突破 AI 大模型测试方向。

- **AI 测试**:自建 RAG 服务,68 个用例覆盖功能/一致性/质量/忠实度/准确性
- **网站测试**:接口测试 + UI 自动化 + SQL 验证 + 性能压测
- **工程化**:GitHub Actions CI/CD 4 层流水线 + Docker 容器化

## 测试用例总览

| 测试层级 | 用例数 | 状态 | 技术栈 |
|---|---|---|---|
| 单元测试 | 8 | ✅ 全通过 | pytest |
| 接口测试 | 14 | ✅ 全通过 | httpx |
| SQL 数据验证 | 10 | ✅ 全通过 | SQLite |
| AI 功能测试 | 14 | ✅ 全通过 | httpx async |
| AI 一致性测试 | 4 | ✅ 全通过 | scikit-learn TF-IDF |
| AI 质量评测 | 7 | ✅ 全通过 | 金标准问答集 |
| RAG 检索质量 | 14 | ✅ 全通过 | ChromaDB |
| RAG 忠实度 | 10 | ✅ 全通过 | 防幻觉断言 |
| RAG 准确性 | 16 | ✅ 全通过 | 事实覆盖率 100% |
| UI 自动化 | 10 | ✅ 全通过 | Playwright |
| **合计** | **96** | **✅** | — |

## 技术栈

| 分类 | 技术 | 用途 |
|---|---|---|
| 语言 | Python 3.12 | 测试脚本 + 被测服务 |
| 测试框架 | pytest 8.3 | fixture/参数化/marker/hook |
| 接口测试 | httpx | 同步+异步 HTTP 客户端 |
| UI 自动化 | Playwright | Chromium 浏览器自动化 |
| 性能测试 | Locust | 渐进加压 + P95 统计 |
| Web 框架 | FastAPI | 自建被测服务(端口 8000/8001) |
| AI 大模型 | 通义千问 qwen-plus | 被测对象 |
| 向量数据库 | ChromaDB | RAG 文档检索 |
| 数据科学 | scikit-learn + numpy | TF-IDF 相似度计算 |
| CI/CD | GitHub Actions | 4 层流水线 + 覆盖率门禁 |
| 容器化 | Docker + docker-compose | 多阶段构建 + 双服务编排 |

## 快速开始

```bash
# 1. 克隆仓库
git clone https://github.com/[你的用户名]/skilltest.git
cd skilltest

# 2. 创建虚拟环境
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Mac/Linux

# 3. 安装依赖
pip install -r requirements.txt
playwright install chromium

# 4. 配置 API Key
cp .env.example .env
# 编辑 .env,填入通义千问 API Key
# DASHSCOPE_API_KEY=sk-xxxxxxxx

# 5. 启动被测服务(两个终端)
uvicorn target_app.app:app --port 8000       # AI 问答服务
uvicorn target_app.rag_app:app --port 8001   # RAG 问答服务

# 6. 运行测试
pytest tests/unit/ -v                        # 单元测试(最快)
pytest tests/api/ -v -m api                  # 接口测试
pytest tests/ai_eval/ -v -m ai               # AI 测试
pytest tests/ui/ -v -m ui                    # UI 自动化
```

## 目录结构

```
skilltest/
├── target_app/                # 被测服务
│   ├── app.py                 # AI 问答服务(端口 8000)
│   ├── rag_app.py             # RAG 问答服务(端口 8001)
│   ├── config.py              # 配置管理
│   ├── prompts.py             # 提示词管理
│   └── knowledge_base/        # RAG 知识库(5 篇文档)
├── tests/
│   ├── conftest.py            # fixture + 日志 hook
│   ├── unit/                  # 单元测试(8 用例)
│   ├── api/                   # 接口测试(14) + SQL 验证(10)
│   ├── ui/                    # UI 自动化(10 用例)
│   ├── ai_eval/               # AI 测试(68 用例)
│   └── performance/           # 性能压测脚本
├── docs/                      # 项目文档
│   ├── resume.md              # 简历
│   ├── interview-self-introduction.md  # 面试自我介绍
│   ├── interview-qa.md        # 面试深挖问题 + 高频考点
│   ├── enterprise-benchmark.md # 企业对标报告
│   ├── automotive-testing-guide.md  # 车载中控屏测试方向
│   └── camera-testing-guide.md       # 相机焦距清晰度测试方向
├── .github/workflows/         # CI/CD 流水线
├── Dockerfile                 # 容器化
├── docker-compose.yml         # 服务编排
├── requirements.txt           # 依赖管理
└── .env.example               # 环境变量模板
```

## 核心亮点

### 1. AI 测试四维体系(68 用例)

```
功能测试(14) ── 健康检查/问答/校验/异常
一致性测试(4) ── TF-IDF + 余弦相似度量化稳定性
质量评测(7)  ── 金标准问答集 + 关键词覆盖率
RAG 专项(40) ── 检索质量 + 忠实度(防幻觉) + 文档准确性
```

### 2. 自建 RAG 被测服务

- FastAPI 封装通义千问 → AI 问答服务(端口 8000)
- ChromaDB 向量检索 + 文档切片 → RAG 服务(端口 8001)
- 不依赖 LangChain,代码透明可控

### 3. CI/CD 4 层流水线

```
单元测试(覆盖率门禁 80%) → 接口测试 → AI 功能测试 → UI 自动化
```

## 文档导航

| 文档 | 说明 |
|---|---|
| [面试自我介绍](docs/interview-self-introduction.md) | 1/2/3 分钟版话术 |
| [简历](docs/resume.md) | 技术栈解析 + 项目经历 + 学习经历 |
| [面试深挖问题](docs/interview-qa.md) | 简历追问 + 高频考点 + 企业场景 |
| [企业对标报告](docs/enterprise-benchmark.md) | 覆盖度 85%,对标岗位匹配分析 |
| [车载中控屏测试方向](docs/automotive-testing-guide.md) | IVI/HMI 测试流程 |
| [相机焦距清晰度测试方向](docs/camera-testing-guide.md) | 小米/荣耀 MTF50/SFR 测试 |
| [覆盖率报告](docs/coverage-report.md) | 代码覆盖率分析 |
| [RAG 测试报告](docs/rag-test-report.md) | RAG 专项测试分析 |

## License

MIT
