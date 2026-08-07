"""RAG 专项测试 —— 文档准确性测试。

覆盖:
1. 答案与文档内容的一致性
2. 事实类问题的准确性验证
3. 多文档交叉验证
4. 答案的可溯源(能定位到哪个文档)

面试讲点:
1. 文档准确性 = 答案的事实陈述与文档一致,不歪曲、不遗漏
2. 可溯源性是 RAG 的核心优势,每个答案应能追溯到源文档
3. 金标准问答集是验证准确性的基础
"""
import pytest
import httpx

pytestmark = pytest.mark.ai

RAG_SERVICE_URL = "http://127.0.0.1:8001"


@pytest.fixture(scope="session")
def rag_client():
    with httpx.Client(base_url=RAG_SERVICE_URL, timeout=120.0) as client:
        yield client


# 金标准问答集:问题 + 期望答案的核心事实
GOLDEN_QA = [
    {
        "question": "软件测试按阶段分有哪几种?",
        "expected_facts": ["单元测试", "集成测试", "系统测试", "验收测试"],
        "min_facts": 3,
    },
    {
        "question": "Bug 生命周期包括哪些阶段?",
        "expected_facts": ["新建", "指派", "修复", "验证", "关闭"],
        "min_facts": 3,
    },
    {
        "question": "测试用例设计方法有哪些?",
        "expected_facts": ["等价类", "边界值", "因果图", "场景法", "错误推测"],
        "min_facts": 3,
    },
    {
        "question": "性能测试的类型有哪些?",
        "expected_facts": ["基准", "负载", "压力", "稳定性", "峰值"],
        "min_facts": 3,
    },
    {
        "question": "大模型测试的维度有哪些?",
        "expected_facts": ["功能", "一致性", "质量", "Prompt"],
        "min_facts": 3,
    },
]


class TestDocumentAccuracy:
    """文档准确性测试。"""

    @pytest.mark.parametrize("case", GOLDEN_QA)
    def test_factual_accuracy(self, rag_client, case):
        """事实类问题的答案应包含文档中的核心事实。"""
        resp = rag_client.post(
            "/api/rag/chat",
            json={"question": case["question"], "top_k": 3},
        )
        body = resp.json()
        answer = body["answer"]

        hits = sum(1 for fact in case["expected_facts"] if fact in answer)
        coverage = hits / len(case["expected_facts"])
        print(
            f"\n[准确性] Q={case['question']!r} "
            f"hits={hits}/{len(case['expected_facts'])} "
            f"coverage={coverage:.0%}"
        )
        assert hits >= case["min_facts"], (
            f"事实覆盖率不足: hits={hits}, 期望>={case['min_facts']}"
        )

    @pytest.mark.parametrize("case", GOLDEN_QA)
    def test_facts_from_documents(self, rag_client, case):
        """答案中的事实应来自检索文档(可溯源)。"""
        resp = rag_client.post(
            "/api/rag/chat",
            json={"question": case["question"], "top_k": 3},
        )
        body = resp.json()
        answer = body["answer"]
        contexts = " ".join(body["retrieved_contexts"])

        # 答案中提到的事实应出现在检索到的文档中
        for fact in case["expected_facts"]:
            if fact in answer:
                assert fact in contexts, (
                    f"事实 '{fact}' 在答案中但不在检索文档中,可能不是来自文档"
                )


class TestAnswerCompleteness:
    """答案完整性测试。"""

    def test_complete_answer_for_list_question(self, rag_client):
        """列举类问题,答案应覆盖多个要点。"""
        resp = rag_client.post(
            "/api/rag/chat",
            json={"question": "列举 HTTP 状态码及含义", "top_k": 3},
        )
        answer = resp.json()["answer"]
        # 应至少提到 3 个状态码
        status_codes = ["200", "201", "204", "301", "302", "400", "401", "403", "404", "500", "502", "503"]
        mentioned = [code for code in status_codes if code in answer]
        print(f"\n[完整性] 提到的状态码: {mentioned}")
        assert len(mentioned) >= 3, f"答案仅提到 {len(mentioned)} 个状态码,完整性不足"

    def test_answer_includes_explanation(self, rag_client):
        """答案不应只列举,还应有解释说明。"""
        resp = rag_client.post(
            "/api/rag/chat",
            json={"question": "什么是 POM 模式?", "top_k": 3},
        )
        answer = resp.json()["answer"]
        # 答案应有足够长度的解释
        assert len(answer) >= 50, "答案过短,缺少解释"
        # 应包含 POM 的核心特征
        assert any(kw in answer for kw in ["Page Object", "页面", "封装", "分离"])


class TestCrossDocument:
    """多文档交叉验证。"""

    def test_retrieved_from_correct_doc(self, rag_client):
        """特定问题应检索到正确的源文档。"""
        resp = rag_client.post(
            "/api/rag/chat",
            json={"question": "性能测试工具有哪些?", "top_k": 3},
        )
        body = resp.json()
        contexts = " ".join(body["retrieved_contexts"])
        # 性能测试工具在性能测试文档中
        assert any(kw in contexts for kw in ["Locust", "JMeter", "k6", "Gatling"]), \
            "应从性能测试文档检索到性能测试工具"
        assert "性能" in contexts or "压测" in contexts, "应检索到性能测试相关文档"

    def test_retrieval_consistency(self, rag_client):
        """同一问题多次检索,结果应相对稳定。"""
        question = "什么是接口测试?"
        results = []
        for _ in range(3):
            resp = rag_client.post(
                "/api/rag/chat",
                json={"question": question, "top_k": 3},
            )
            body = resp.json()
            # 取第一个(最相关)文档的前 50 字作为指纹
            fingerprint = body["retrieved_contexts"][0][:50] if body["retrieved_contexts"] else ""
            results.append(fingerprint)

        print(f"\n[检索一致性] 3 次检索结果指纹: {results}")
        # 至少 2 次结果应相同(允许微小波动)
        unique_results = set(results)
        assert len(unique_results) <= 2, f"检索结果波动过大: {len(unique_results)} 种不同结果"
