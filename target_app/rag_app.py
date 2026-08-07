"""RAG 服务 —— 基于文档检索的大模型问答。

架构:
1. 启动时加载 knowledge_base/ 下的文档,切片后存入 ChromaDB 向量库
2. 用户提问时,先从向量库检索相关文档片段
3. 将检索到的文档作为上下文,连同问题一起发给通义千问
4. 大模型基于文档内容生成回答(减少幻觉)

面试讲点:
1. RAG 是企业级大模型落地的主流架构,解决知识时效性和幻觉问题
2. 自己实现 RAG 服务而非用 LangChain,代码透明可控,便于测试
3. 检索质量 + 生成质量双重保障,是 RAG 测试的核心
"""
import os
import time
import logging
import glob
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import httpx
import chromadb

from target_app.config import settings

logger = logging.getLogger("rag_app")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

app = FastAPI(
    title="RAG 智能问答服务(被测服务)",
    description="基于文档检索的通义千问问答服务,作为 RAG 测试项目的被测对象",
    version="1.0.0",
)

# 通义千问 Embedding API(文本向量化)
EMBEDDING_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/embeddings"
EMBEDDING_MODEL = "text-embedding-v3"

# 知识库文档目录
KNOWLEDGE_BASE_DIR = os.path.join(os.path.dirname(__file__), "knowledge_base")

# ChromaDB 客户端(内存模式,重启后清空,适合测试)
_chroma_client = None
_collection = None


class RAGChatRequest(BaseModel):
    """RAG 问答请求体。"""

    question: str = Field(..., min_length=1, max_length=2000, description="用户问题")
    top_k: int = Field(3, ge=1, le=10, description="检索文档数量")


class RAGChatResponse(BaseModel):
    """RAG 问答响应体。"""

    answer: str
    retrieved_contexts: list[str]       # 检索到的文档片段
    retrieval_scores: list[float]       # 检索相关度分数
    elapsed_ms: float                   # 端到端耗时(毫秒)
    model: str
    tokens: dict | None = None


class SimpleEmbeddingFunction:
    """通义千问 Embedding 包装器(适配 ChromaDB 接口)。

    ChromaDB 需要一个 embedding_function,我们用通义千问的 API 实现。
    """

    def __init__(self):
        self.api_key = settings.DASHSCOPE_API_KEY
        self.url = EMBEDDING_URL
        self.model = EMBEDDING_MODEL

    def name(self) -> str:
        """ChromaDB 用于标识 embedding 函数(新版必需)。"""
        return "qwen_text_embedding_v3"

    def __call__(self, input: list[str]) -> list[list[float]]:
        """将文本列表转为向量(分批处理,避免超出 API 限制)。"""
        return self.embed_documents(input)

    def embed_documents(self, input: list[str]) -> list[list[float]]:
        """文档向量化(用于入库)。"""
        return self._embed(input)

    def embed_query(self, input: list[str]) -> list[list[float]]:
        """查询向量化(用于检索)。"""
        return self._embed(input)

    def _embed(self, input: list[str]) -> list[list[float]]:
        """实际调用通义千问 Embedding API。"""
        if not self.api_key:
            # 无 Key 时返回随机向量(仅用于初始化,不保证检索质量)
            import random
            return [[random.random() for _ in range(1024)] for _ in input]

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        # 通义千问 embedding API 单次最多 25 条,分批处理
        all_embeddings = []
        batch_size = 10
        with httpx.Client(timeout=60.0) as client:
            for i in range(0, len(input), batch_size):
                batch = input[i:i + batch_size]
                # 截断过长文本(单条最大 2048 字符)
                batch = [text[:2048] if len(text) > 2048 else text for text in batch]
                payload = {"model": self.model, "input": batch}
                resp = client.post(self.url, headers=headers, json=payload)
                if resp.status_code != 200:
                    logger.error("Embedding API 错误: %s %s", resp.status_code, resp.text[:300])
                    resp.raise_for_status()
                data = resp.json()
                batch_embeddings = sorted(data["data"], key=lambda x: x["index"])
                all_embeddings.extend([item["embedding"] for item in batch_embeddings])

        return all_embeddings


def load_documents() -> list[dict]:
    """加载知识库目录下的所有 Markdown 文档。

    Returns:
        文档列表,每项含 doc_id, content, source
    """
    docs = []
    md_files = sorted(glob.glob(os.path.join(KNOWLEDGE_BASE_DIR, "*.md")))
    for file_path in md_files:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        doc_id = os.path.splitext(os.path.basename(file_path))[0]
        docs.append({"doc_id": doc_id, "content": content, "source": file_path})
    logger.info("加载知识库文档 %d 篇", len(docs))
    return docs


def split_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """将长文本按 chunk_size 切片,带 overlap 防止信息断裂。

    面试讲点:切片策略影响检索质量,chunk 太小丢上下文,太大稀释相关性。
    """
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start = end - overlap
    return chunks


def init_vector_store():
    """初始化 ChromaDB 向量库,加载并索引文档。"""
    global _chroma_client, _collection

    if _collection is not None:
        return _collection

    logger.info("初始化 ChromaDB 向量库...")
    _chroma_client = chromadb.PersistentClient(path=os.path.join(os.path.dirname(__file__), "..", ".chromadb"))

    embedding_fn = SimpleEmbeddingFunction()
    _collection = _chroma_client.get_or_create_collection(
        name="knowledge_base",
        embedding_function=embedding_fn,
        metadata={"description": "软件测试知识库"},
    )

    # 加载文档并切片
    docs = load_documents()
    all_chunks = []
    all_ids = []
    all_metadatas = []

    for doc in docs:
        chunks = split_text(doc["content"])
        for i, chunk in enumerate(chunks):
            chunk_id = f"{doc['doc_id']}_chunk_{i}"
            all_chunks.append(chunk)
            all_ids.append(chunk_id)
            all_metadatas.append({"source": doc["doc_id"], "chunk_index": i})

    # 批量插入(若已存在则跳过)
    existing = _collection.count()
    if existing < len(all_chunks):
        _collection.upsert(
            ids=all_ids,
            documents=all_chunks,
            metadatas=all_metadatas,
        )
        logger.info("索引文档切片 %d 条(原有 %d)", len(all_chunks), existing)
    else:
        logger.info("向量库已有 %d 条切片,跳过索引", existing)

    return _collection


def retrieve_contexts(question: str, top_k: int = 3) -> tuple[list[str], list[float]]:
    """从向量库检索与问题相关的文档片段。

    Returns:
        (文档片段列表, 相关度分数列表)
    """
    collection = init_vector_store()
    results = collection.query(
        query_texts=[question],
        n_results=top_k,
        include=["documents", "distances"],
    )
    documents = results["documents"][0] if results["documents"] else []
    distances = results["distances"][0] if results["distances"] else []
    # ChromaDB 返回的是 distance(越小越相似),转为 similarity 分数
    scores = [1 - d for d in distances] if distances else []
    return documents, scores


async def generate_answer(question: str, contexts: list[str]) -> dict:
    """调用通义千问,基于检索到的文档生成回答。

    Returns:
        含 answer, model, tokens 的字典
    """
    if not settings.DASHSCOPE_API_KEY:
        raise HTTPException(status_code=500, detail="DASHSCOPE_API_KEY 未配置")

    # 拼接上下文
    context_text = "\n\n---\n\n".join([f"文档片段{i+1}:\n{ctx}" for i, ctx in enumerate(contexts)])

    system_prompt = (
        "你是一个基于知识库的问答助手。请根据以下检索到的文档片段回答用户问题。"
        "要求:\n"
        "1. 只基于文档内容回答,不要编造信息\n"
        "2. 如果文档中没有相关信息,请明确说明'文档中未提及'\n"
        "3. 回答简洁准确,可分点说明"
    )
    user_prompt = f"检索到的文档片段:\n\n{context_text}\n\n用户问题:{question}"

    headers = {
        "Authorization": f"Bearer {settings.DASHSCOPE_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.QWEN_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }

    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(settings.DASHSCOPE_URL, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()

    return {
        "answer": data["choices"][0]["message"]["content"],
        "model": data.get("model", settings.QWEN_MODEL),
        "tokens": data.get("usage"),
    }


@app.on_event("startup")
async def startup_event():
    """服务启动时初始化向量库。"""
    logger.info("RAG 服务启动,开始初始化向量库...")
    init_vector_store()
    logger.info("向量库初始化完成")


@app.get("/api/rag/health")
def health() -> dict:
    """健康检查接口。"""
    try:
        collection = init_vector_store()
        doc_count = collection.count()
        return {
            "status": "ok",
            "model": settings.QWEN_MODEL,
            "embedding_model": EMBEDDING_MODEL,
            "api_key_configured": bool(settings.DASHSCOPE_API_KEY),
            "indexed_chunks": doc_count,
        }
    except Exception as e:
        return {"status": "error", "detail": str(e)}


@app.post("/api/rag/chat", response_model=RAGChatResponse)
async def rag_chat(req: RAGChatRequest) -> RAGChatResponse:
    """RAG 问答主接口。

    流程:
    1. 从向量库检索相关文档
    2. 基于文档调用大模型生成回答
    3. 返回答案 + 检索上下文(便于测试评估)
    """
    start = time.perf_counter()

    # 1. 检索
    contexts, scores = retrieve_contexts(req.question, top_k=req.top_k)
    if not contexts:
        raise HTTPException(status_code=500, detail="向量库为空,无法检索")

    # 2. 生成
    try:
        result = await generate_answer(req.question, contexts)
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=502, detail=f"大模型上游错误: {e.response.status_code}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    elapsed_ms = (time.perf_counter() - start) * 1000

    return RAGChatResponse(
        answer=result["answer"],
        retrieved_contexts=contexts,
        retrieval_scores=scores,
        elapsed_ms=round(elapsed_ms, 2),
        model=result["model"],
        tokens=result["tokens"],
    )


@app.get("/api/rag/documents")
def list_documents() -> dict:
    """列出知识库中的文档(便于调试和测试)。"""
    docs = load_documents()
    return {
        "total": len(docs),
        "documents": [{"doc_id": d["doc_id"], "length": len(d["content"])} for d in docs],
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "target_app.rag_app:app",
        host="127.0.0.1",
        port=8001,
        reload=True,
    )
