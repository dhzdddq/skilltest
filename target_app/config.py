"""配置加载模块 —— 从 .env 读取环境变量。

面试讲点:
1. 使用 python-dotenv 隔离敏感信息,Key 不进代码库
2. 集中管理配置,便于不同环境(开发/测试/生产)切换
"""
import os
from dotenv import load_dotenv

# 加载项目根目录的 .env 文件
load_dotenv()


class Settings:
    """全局配置单例。"""

    # 通义千问(百炼平台)配置
    DASHSCOPE_API_KEY: str = os.getenv("DASHSCOPE_API_KEY", "")
    QWEN_MODEL: str = os.getenv("QWEN_MODEL", "qwen-plus")

    # 通义千问 OpenAI 兼容模式端点
    DASHSCOPE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"

    # 服务配置
    AI_SERVICE_PORT: int = int(os.getenv("AI_SERVICE_PORT", "8000"))

    # 被测公开网站
    TARGET_WEBSITE: str = os.getenv("TARGET_WEBSITE", "https://practicesoftwaretesting.com")

    # 调用大模型的超时时间(秒)—— 用于测试超时场景
    # detailed 风格生成长文本较慢,留足余量
    REQUEST_TIMEOUT: float = 60.0


settings = Settings()
