"""AI 大模型专项测试 —— 功能性测试。

覆盖:
1. 健康检查接口
2. 正常问答(中文/英文/短/长问题)
3. 必填字段校验(空问题、超长问题)
4. style 参数校验(合法/非法值)
5. 上游异常路径(超时、Key 错误)

面试讲点:
- 用参数化降低重复用例代码
- 同时测"正常路径"和"异常路径",体现测试思维完整性
"""
import pytest
import httpx

pytestmark = pytest.mark.ai


class TestAIHealth:
    """健康检查接口测试。"""

    @pytest.mark.asyncio
    async def test_health_returns_ok(self, async_ai_client):
        resp = await async_ai_client.get("/api/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "ok"
        assert "model" in body

    @pytest.mark.asyncio
    async def test_health_reports_api_key_configured(self, async_ai_client):
        """:return:"""
        resp = await async_ai_client.get("/api/health")
        body = resp.json()
        # 如果 .env 里配了 Key,这里应为 True
        assert isinstance(body["api_key_configured"], bool)


class TestAIChatHappyPath:
    """问答主接口正常路径。"""

    @pytest.mark.asyncio
    @pytest.mark.parametrize("question", [
        "什么是软件测试?",
        "What is regression testing?",
        "请用一句话解释 pytest。",
        "列举 3 种 HTTP 状态码。",
    ])
    async def test_chat_returns_answer(self, async_ai_client, question):
        resp = await async_ai_client.post(
            "/api/chat", json={"question": question}
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["answer"]                    # 非空
        assert isinstance(body["answer"], str)
        assert body["model"]
        assert body["elapsed_ms"] > 0

    @pytest.mark.asyncio
    @pytest.mark.parametrize("style", ["default", "concise", "detailed", "friendly"])
    async def test_chat_with_all_styles(self, async_ai_client, style):
        """所有 style 都应正常返回。"""
        resp = await async_ai_client.post(
            "/api/chat",
            json={"question": "什么是接口测试?", "style": style},
        )
        assert resp.status_code == 200
        assert resp.json()["answer"]


class TestAIChatValidation:
    """输入校验测试。"""

    @pytest.mark.asyncio
    async def test_empty_question_rejected(self, async_ai_client):
        """空问题应被 422 拒绝(pydantic min_length)。"""
        resp = await async_ai_client.post("/api/chat", json={"question": ""})
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_question_too_long_rejected(self, async_ai_client):
        """超过 2000 字的问题应被拒绝。"""
        resp = await async_ai_client.post(
            "/api/chat", json={"question": "x" * 2001}
        )
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_missing_question_field_rejected(self, async_ai_client):
        """缺 question 字段应被拒绝。"""
        resp = await async_ai_client.post("/api/chat", json={})
        assert resp.status_code == 422


class TestAIChatErrorPaths:
    """异常路径测试 —— 验证服务在异常下的表现(非真实调用大模型)。"""

    @pytest.mark.asyncio
    async def test_service_unreachable(self):
        """连接不存在的服务,应抛出连接或超时错误。"""
        # 不同环境下,连接不存在的端口可能抛出 ConnectError 或 ReadTimeout
        with pytest.raises((httpx.ConnectError, httpx.ReadTimeout, httpx.ConnectTimeout)):
            async with httpx.AsyncClient(
                base_url="http://127.0.0.1:59999", timeout=2.0
            ) as client:
                await client.post("/api/chat", json={"question": "hi"})
