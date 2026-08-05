"""单元测试 —— 针对本地 target_app 的纯函数逻辑。

不依赖外部服务(大模型/网站),纯函数测试,运行极快。
"""
import pytest

from target_app.prompts import build_messages, SYSTEM_PROMPT, PROMPT_VARIANTS


class TestBuildMessages:
    def test_default_style_no_extra_prefix(self):
        msgs = build_messages("你好")
        assert len(msgs) == 2
        assert msgs[0]["role"] == "system"
        assert msgs[0]["content"] == SYSTEM_PROMPT
        assert msgs[1]["content"] == "你好"

    @pytest.mark.parametrize("style", ["concise", "detailed", "friendly"])
    def test_named_style_prepends_directive(self, style):
        msgs = build_messages("什么是测试?", style=style)
        user_content = msgs[1]["content"]
        assert PROMPT_VARIANTS[style] in user_content

    def test_unknown_style_falls_back_to_default(self):
        """未知 style 不应报错,行为同 default。"""
        msgs = build_messages("你好", style="nonexistent")
        assert msgs[1]["content"] == "你好"

    def test_system_prompt_is_non_empty_string(self):
        assert isinstance(SYSTEM_PROMPT, str) and SYSTEM_PROMPT


class TestPromptVariants:
    def test_all_variants_are_non_empty(self):
        for name, text in PROMPT_VARIANTS.items():
            assert text, f"风格 {name} 的提示词为空"

    def test_variants_are_distinct(self):
        values = list(PROMPT_VARIANTS.values())
        assert len(set(values)) == len(values), "存在重复的提示词风格"
