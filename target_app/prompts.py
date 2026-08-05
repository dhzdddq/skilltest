"""提示词模板 —— 集中管理所有 prompt,便于测试与对比。

面试讲点:
1. 提示词工程:把 prompt 当成"代码"管理,可测试、可对比、可回归
2. 系统提示词约束模型行为,降低输出不确定性
"""

# 系统提示词:约束助手人格与回答风格
SYSTEM_PROMPT = (
    "你是一个简洁友好的智能问答助手。"
    "请用中文回答,内容准确、条理清晰,避免冗长。"
    "如果不确定,请明确说明,不要编造信息。"
)

# 通用问答模板
CHAT_TEMPLATE = "{user_question}"

# 摘要模板(预留扩展)
SUMMARY_TEMPLATE = "请用不超过 100 字概括以下内容:\n\n{content}"

# 不同风格提示词 —— 用于 prompt 对比测试
PROMPT_VARIANTS = {
    "concise": "请用一句话回答。",
    "detailed": "请详细解释,分点说明。",
    "friendly": "请用亲切的口吻回答,可加一个 emoji。",
}


def build_messages(user_question: str, style: str = "default") -> list[dict]:
    """构造请求大模型的消息体。

    Args:
        user_question: 用户问题
        style: 提示词风格(default/concise/detailed/friendly)

    Returns:
        OpenAI 兼容的 messages 列表
    """
    extra = PROMPT_VARIANTS.get(style, "")
    content = f"{extra}\n{user_question}" if extra else user_question
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": content},
    ]
