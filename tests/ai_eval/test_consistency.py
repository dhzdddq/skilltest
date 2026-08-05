"""AI 大模型专项测试 —— 一致性测试。

核心问题:大模型的输出具有不确定性,相同输入多次调用可能得到不同答案。
本测试通过多次调用 + 文本相似度计算,量化"一致性"。

面试讲点:
1. 大模型测试与传统接口测试的核心区别 —— 输出非确定性
2. 用 TF-IDF + 余弦相似度量化"答案是否稳定"
3. 设定阈值(如 0.6),低于阈值视为一致性退化
"""
import pytest
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

pytestmark = pytest.mark.ai


def pairwise_similarities(texts: list[str]) -> np.ndarray:
    """计算一组文本两两之间的余弦相似度矩阵。"""
    if len(texts) < 2:
        return np.array([[1.0]])
    tfidf = TfidfVectorizer().fit_transform(texts)
    return cosine_similarity(tfidf)


def avg_similarity(texts: list[str]) -> float:
    """计算平均两两相似度(对角线除外)。"""
    sim = pairwise_similarities(texts)
    n = sim.shape[0]
    if n < 2:
        return 1.0
    # 取上三角(不含对角线)的平均值
    upper = sim[np.triu_indices(n, k=1)]
    return float(upper.mean())


class TestConsistency:
    """相同输入多次调用,响应应保持较高一致性。"""

    @pytest.mark.asyncio
    @pytest.mark.parametrize("question", [
        "什么是软件测试?",
        "请用一句话解释什么是回归测试。",
    ])
    async def test_answer_consistency(self, async_ai_client, question, sample_questions):
        """同一问题调用 N 次,答案平均相似度应 >= 0.6。"""
        n = 5
        answers = []
        for _ in range(n):
            resp = await async_ai_client.post(
                "/api/chat", json={"question": question}
            )
            assert resp.status_code == 200
            answers.append(resp.json()["answer"])

        sim = avg_similarity(answers)
        print(f"\n[一致性] 问题={question!r} 平均相似度={sim:.3f}")
        assert sim >= 0.6, f"一致性过低: {sim:.3f},答案差异过大"

    @pytest.mark.asyncio
    async def test_latency_stability(self, async_ai_client):
        """连续调用 10 次,延迟分布应稳定(P95 不应远超均值)。"""
        latencies = []
        for _ in range(10):
            resp = await async_ai_client.post(
                "/api/chat", json={"question": "什么是接口测试?"}
            )
            assert resp.status_code == 200
            latencies.append(resp.json()["elapsed_ms"])

        latencies = np.array(latencies)
        mean_ms = latencies.mean()
        p95_ms = float(np.percentile(latencies, 95))
        print(f"\n[延迟] mean={mean_ms:.0f}ms p95={p95_ms:.0f}ms")

        # P95 不应超过均值的 3 倍(经验阈值,可调)
        assert p95_ms < mean_ms * 3, f"延迟波动过大: mean={mean_ms} p95={p95_ms}"
