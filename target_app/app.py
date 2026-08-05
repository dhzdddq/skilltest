"""本地被测 AI 服务 —— FastAPI 封装通义千问智能问答助手。

面试讲点:
1. 为什么自己封装一层:模拟真实业务系统对大模型的集成,而非直接测第三方 API
2. 错误处理与可观测性:统一错误码、记录耗时,便于后续测试断言
3. OpenAI 兼容模式:不依赖 SDK,直接 httpx 调用,代码透明
"""
import time
import logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import httpx

from target_app.config import settings
from target_app.prompts import build_messages

logger = logging.getLogger("target_app")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

app = FastAPI(
    title="智能问答助手(被测服务)",
    description="封装通义千问的本地服务,作为 AI 测试项目的被测对象",
    version="1.0.0",
)


class ChatRequest(BaseModel):
    """问答请求体。"""

    question: str = Field(..., min_length=1, max_length=2000, description="用户问题")
    style: str = Field("default", description="回答风格: default/concise/detailed/friendly")


class ChatResponse(BaseModel):
    """问答响应体。"""

    answer: str
    model: str
    elapsed_ms: float          # 端到端耗时(毫秒)
    tokens: dict | None = None # token 用量(若上游返回)


@app.get("/api/health")
def health() -> dict:
    """健康检查接口。"""
    return {
        "status": "ok",
        "model": settings.QWEN_MODEL,
        "api_key_configured": bool(settings.DASHSCOPE_API_KEY),
    }


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest) -> ChatResponse:
    """智能问答主接口。

    流程:
    1. 校验输入(pydantic 自动完成)
    2. 构造 prompt
    3. 调用通义千问 OpenAI 兼容接口
    4. 记录耗时并返回
    """
    if not settings.DASHSCOPE_API_KEY:
        raise HTTPException(status_code=500, detail="DASHSCOPE_API_KEY 未配置")

    messages = build_messages(req.question, req.style)
    headers = {
        "Authorization": f"Bearer {settings.DASHSCOPE_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.QWEN_MODEL,
        "messages": messages,
    }

    start = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=settings.REQUEST_TIMEOUT) as client:
            resp = await client.post(
                settings.DASHSCOPE_URL, headers=headers, json=payload
            )
        resp.raise_for_status()
        data = resp.json()
    except httpx.TimeoutException:
        logger.error("调用大模型超时 question=%s", req.question[:50])
        raise HTTPException(status_code=504, detail="大模型调用超时")
    except httpx.HTTPStatusError as e:
        logger.error("大模型返回非 2xx: %s", e.response.text[:200])
        raise HTTPException(status_code=502, detail=f"大模型上游错误: {e.response.status_code}")
    except Exception as e:
        logger.exception("调用大模型发生未预期异常")
        raise HTTPException(status_code=500, detail=str(e))

    elapsed_ms = (time.perf_counter() - start) * 1000

    try:
        answer = data["choices"][0]["message"]["content"]
        tokens = data.get("usage")
    except (KeyError, IndexError):
        raise HTTPException(status_code=502, detail="大模型响应格式异常")

    logger.info(
        "chat ok question=%s... elapsed_ms=%.0f tokens=%s",
        req.question[:30], elapsed_ms, tokens,
    )
    return ChatResponse(
        answer=answer,
        model=data.get("model", settings.QWEN_MODEL),
        elapsed_ms=round(elapsed_ms, 2),
        tokens=tokens,
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "target_app.app:app",
        host="127.0.0.1",
        port=settings.AI_SERVICE_PORT,
        reload=True,
    )
