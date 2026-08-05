# 测试岗面试项目

一个面向测试岗求职的完整项目,包含两条测试主线:

1. **网站全流程测试**:针对公开练习网站 [Practice Software Testing](https://practicesoftwaretesting.com)
2. **AI 大模型接入测试**:针对本地 FastAPI 封装的通义千问智能问答服务

## 技术栈

- 语言:Python 3.12
- 测试框架:pytest
- 接口测试:requests
- UI 自动化:Playwright
- 性能测试:Locust
- 报告:Allure
- AI 评测:numpy + scikit-learn(文本相似度)

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt
playwright install

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env 填入百炼 API Key

# 3. 启动本地被测 AI 服务
uvicorn target_app.app:app --reload --port 8000

# 4. 跑测试
pytest                                  # 全部
pytest tests/api/ -v                    # 仅接口
pytest tests/ai_eval/ -v                # 仅 AI 专项(亮点)
pytest --alluredir=reports/allure-results  # 生成报告
allure serve reports/allure-results
```

## 目录结构

详见 [.trae/skills/qa-interview-project/SKILL.md](.trae/skills/qa-interview-project/SKILL.md)

## 面试讲解

见 [docs/interview-narrative.md](docs/interview-narrative.md)
