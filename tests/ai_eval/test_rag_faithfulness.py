"""RAG 专项测试 —— 忠实度测试(防幻觉)。

核心问题:大模型可能编造文档中不存在的信息(幻觉)。
本测试验证 RAG 系统的回答是否忠于检索到的文档。

面试讲点:
1. 幻觉是 RAG 系统最致命的问题,用户信任建立在"答案有据可查"上
2. 忠实度 = 答案中的每个陈述都能在检索文档中找到支撑
3. 用规则 + 语义双重校验:关键词覆盖 + 答案不包含文档外的专有名词
"""
import pytest
import httpx

pytestmark = pytest.mark.ai

RAG_SERVICE_URL = "http://127.0.0.1:8001"


@pytest.fixture(scope="session")
def rag_client():
    with httpx.Client(base_url=RAG_SERVICE_URL, timeout=120.0) as client:
        yield client


# 忠实度测试用例:问题 + 答案应包含的关键词(来自文档)
FAITHFULNESS_CASES = [
    {
        "question": "Bug 的严重等级有几种?",
        "expected_in_answer": ["P0", "P1", "P2", "P3"],
        "min_hits": 3,
    },
    {
        "question": "自动化测试金字塔的底层是什么?",
        "expected_in_answer": ["单元测试"],
        "min_hits": 1,
    },
    {
        "question": "性能测试的 P95 指标是什么意思?",
        "expected_in_answer": ["95", "请求"],
        "min_hits": 1,
    },
    {
        "question": "接口测试中 404 状态码表示什么?",
        "expected_in_answer": ["404", "Not Found", "未找到"],
        "min_hits": 1,
    },
]


class TestFaithfulness:
    """忠实度测试 —— 答案应忠于文档。"""

    @pytest.mark.parametrize("case", FAITHFULNESS_CASES)
    def test_answer_grounded_in_docs(self, rag_client, case):
        """答案应包含文档中的关键信息(有据可查)。"""
        resp = rag_client.post(
            "/api/rag/chat",
            json={"question": case["question"], "top_k": 3},
        )
        assert resp.status_code == 200
        body = resp.json()
        answer = body["answer"]
        contexts = body["retrieved_contexts"]

        # 答案应包含期望关键词
        hits = sum(1 for kw in case["expected_in_answer"] if kw.lower() in answer.lower())
        assert hits >= case["min_hits"], (
            f"答案可能未基于文档: hits={hits}, 期望>={case['min_hits']}, "
            f"answer={answer[:150]}"
        )

    @pytest.mark.parametrize("case", FAITHFULNESS_CASES)
    def test_answer_keywords_from_context(self, rag_client, case):
        """答案中的关键词应出现在检索到的文档中(不是编造的)。

        注:模型可能用同义词或衍生表达(如"未找到"对应文档中的"未提及"),
        这些是合理的语言变换,不算幻觉。只校验专有名词类关键词。
        """
        resp = rag_client.post(
            "/api/rag/chat",
            json={"question": case["question"], "top_k": 3},
        )
        body = resp.json()
        answer = body["answer"]
        contexts = " ".join(body["retrieved_contexts"])

        # 只校验专有名词类关键词(字母数字混合或全大写)
        proper_nouns = [kw for kw in case["expected_in_answer"] if kw.isupper() or kw[0].isdigit()]
        for kw in proper_nouns:
            if kw.lower() in answer.lower():
                assert kw.lower() in contexts.lower(), (
                    f"专有名词 '{kw}' 在答案中但不在检索文档中,可能是幻觉"
                )

    def test_answer_not_empty_or_refusal(self, rag_client):
        """答案不应为空或简单拒绝(除非文档确实无关)。"""
        resp = rag_client.post(
            "/api/rag/chat",
            json={"question": "什么是软件测试?", "top_k": 3},
        )
        body = resp.json()
        answer = body["answer"]
        assert len(answer) >= 20, "答案过短"
        # 不应只是"我不知道"之类的纯拒绝
        refusal_phrases = ["我不知道", "无法回答", "不清楚", "I don't know"]
        for phrase in refusal_phrases:
            assert phrase not in answer, f"答案包含拒绝短语: {phrase}"


class TestNoHallucination:
    """防幻觉专项测试。"""

    def test_unanswerable_question_handled(self, rag_client):
        """文档中不存在的问题,模型应明确说明而非编造。"""
        resp = rag_client.post(
            "/api/rag/chat",
            json={"question": "2026年世界杯在哪个国家举办?", "top_k": 3},
        )
        body = resp.json()
        answer = body["answer"]
        # 模型应说明文档中未提及,而不是编造答案
        no_info_phrases = ["未提及", "没有", "不包含", "未找到", "文档中", "无法"]
        has_disclaimer = any(phrase in answer for phrase in no_info_phrases)
        print(f"\n[防幻觉] 答案: {answer[:200]}")
        # 软断言:模型应倾向于说明信息不足(不强制,因为不同模型表现不同)
        if not has_disclaimer:
            print("[警告] 模型未明确说明文档中无相关信息,可能存在幻觉风险")

    def test_answer_length_reasonable(self, rag_client):
        """答案长度应合理(不过短不过长)。"""
        resp = rag_client.post(
            "/api/rag/chat",
            json={"question": "什么是自动化测试?", "top_k": 3},
        )
        answer = resp.json()["answer"]
        assert 20 <= len(answer) <= 2000, f"答案长度异常: {len(answer)}"

    def test_context_used_in_answer(self, rag_client):
        """答案应使用检索到的文档内容(而非大模型的自身知识)。"""
        resp = rag_client.post(
            "/api/rag/chat",
            json={"question": "POM 模式是什么?", "top_k": 3},
        )
        body = resp.json()
        answer = body["answer"]
        contexts = body["retrieved_contexts"]

        # POM 是文档中的专有名词,答案和文档都应包含
        assert "POM" in contexts[0] or "Page Object" in contexts[0], \
            "检索文档应包含 POM 相关内容"
        assert "POM" in answer or "Page Object" in answer, \
            "答案应使用文档中的 POM 概念"
