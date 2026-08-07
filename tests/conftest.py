"""pytest 公共配置与 fixture。

面试讲点:
1. conftest.py 是 pytest 的"依赖注入容器",fixture 在此集中管理
2. 通过 base_url fixture 把被测环境地址参数化,便于切换测试环境
3. async client fixture 复用连接池,提升测试性能
"""
import os
import asyncio
import pytest
import httpx
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


# ============ 日志捕获(让通过用例的 print 也进 HTML 报告)============
@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """捕获所有用例的 stdout,包括通过的用例。

    pytest-html 4.x 默认只展示失败用例的日志,
    此 hook 把通过用例的 print 输出也写入 report.longrepr,
    使报告里能看到完整日志。
    """
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.passed:
        captured = ""
        for section_name, section_data in getattr(report, "sections", []):
            if "stdout" in section_name.lower():
                captured += section_data
        if captured.strip():
            report.longrepr = captured.strip()

# ============ 被测目标配置 ============
TARGET_WEBSITE = os.getenv("TARGET_WEBSITE", "https://practicesoftwaretesting.com")
TARGET_API = os.getenv("TARGET_API", "https://api.practicesoftwaretesting.com")
AI_SERVICE_URL = f"http://127.0.0.1:{os.getenv('AI_SERVICE_PORT', '8000')}"


# ============ 网站 fixture ============
@pytest.fixture(scope="session")
def base_url() -> str:
    """被测公开网站根 URL(UI 测试用)。"""
    return TARGET_WEBSITE


@pytest.fixture(scope="session")
def api_base_url() -> str:
    """被测 API 域名(接口测试用,前后端分离架构)。"""
    return TARGET_API


@pytest.fixture(scope="session")
def api_client(api_base_url) -> httpx.Client:
    """同步 HTTP client —— 用于接口测试。

    指向后端 API 域名(api.practicesoftwaretesting.com),
    而非前端 Angular 站点(返回 HTML)。
    scope=session 表示整个测试会话复用一个 client,节省连接建立开销。
    """
    with httpx.Client(base_url=api_base_url, timeout=15.0) as client:
        yield client


# ============ AI 服务 fixture ============
@pytest.fixture(scope="session")
def ai_service_url() -> str:
    """本地被测 AI 服务地址。"""
    return AI_SERVICE_URL


@pytest.fixture(scope="session")
async def async_ai_client():
    """异步 HTTP client —— 用于 AI 服务测试。

    AI 调用通常较慢,用 async 并发可显著缩短一致性测试等场景的耗时。
    """
    async with httpx.AsyncClient(base_url=AI_SERVICE_URL, timeout=60.0) as client:
        yield client


# ============ 通用工具 fixture ============
@pytest.fixture(scope="session")
def event_loop():
    """全局事件循环,避免 pytest-asyncio 重复创建。

    注意:pytest-asyncio 0.24+ 推荐使用 asyncio_mode=auto,
    此 fixture 仅为兼容性保留。
    """
    import asyncio
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def sample_questions() -> list[str]:
    """一组标准测试问题 —— 用于一致性测试与质量评测。"""
    return [
        "什么是软件测试?",
        "请用一句话解释什么是回归测试。",
        "列举三种常见的 HTTP 状态码及含义。",
        "Pytest 和 unittest 有什么区别?",
        "什么是接口测试?",
    ]


@pytest.fixture
def ai_styles() -> list[str]:
    """所有支持的回答风格。"""
    return ["default", "concise", "detailed", "friendly"]
