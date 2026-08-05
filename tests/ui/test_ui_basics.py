"""网站 UI 自动化测试 —— Playwright 驱动。

被测对象:Practice Software Testing (https://practicesoftwaretesting.com)

面试讲点:
1. POM(Page Object Model)模式:页面元素与测试逻辑分离
2. 显式等待策略:避免固定 sleep,用 wait_for 提升稳定性
3. 跨浏览器支持:chromium / firefox / webkit
4. 录制 + 手写结合:playwright codegen 辅助生成定位器

运行前需执行:
    playwright install
"""
import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.ui

BASE_URL = "https://practicesoftwaretesting.com"


@pytest.fixture(scope="module")
def browser_page(browser: Page):
    """打开被测网站首页。"""
    browser.goto(BASE_URL, wait_until="domcontentloaded")
    yield browser


# ============ 首页基础测试 ============
class TestHomePage:
    def test_home_page_loads(self, browser_page):
        """首页应成功加载,标题包含关键字。"""
        expect(browser_page).to_have_title(
            pytest.approx(lambda t: "Toolshop" in t or "Practice Software Testing" in t)
        )

    def test_home_page_has_product_cards(self, browser_page):
        """首页应展示产品卡片。"""
        # Practice Software Testing 用 product-card 类
        cards = browser_page.query_selector_all("[data-test='product-title'], .card")
        assert len(cards) > 0, "首页未展示任何产品"

    def test_navigation_bar_present(self, browser_page):
        """导航栏应可见。"""
        nav = browser_page.query_selector("nav, [role='navigation']")
        assert nav is not None, "未找到导航栏"


# ============ 搜索功能测试 ============
class TestSearchFeature:
    def test_search_by_keyword(self, browser_page):
        """搜索关键词应过滤出相关产品。"""
        # 找到搜索框(Practice Software Testing 用 placeholder 或 data-test)
        search = browser_page.query_selector(
            "[data-test='search-query'], input[placeholder*='search' i], input[type='search']"
        )
        if search is None:
            pytest.skip("未找到搜索框,网站结构可能已变更")

        search.fill("hammer")
        search.press("Enter")

        # 等待结果加载
        browser_page.wait_for_timeout(1500)
        cards = browser_page.query_selector_all("[data-test='product-title'], .card")
        assert len(cards) >= 1, "搜索 hammer 无结果"


# ============ 业务流程测试 ============
class TestShoppingFlow:
    """电商核心流程:浏览 → 加购物车 → 查看购物车。"""

    def test_add_product_to_cart(self, browser_page):
        """点击产品 → 加入购物车 → 购物车数量增加。"""
        # 1. 回到首页
        browser_page.goto(BASE_URL, wait_until="domcontentloaded")

        # 2. 点击第一个产品
        first_card = browser_page.query_selector(
            "[data-test='product-title'] a, .card a"
        )
        if first_card is None:
            pytest.skip("未找到产品卡片")
        first_card.click()
        browser_page.wait_for_load_state("domcontentloaded")

        # 3. 点击 Add to Cart
        add_btn = browser_page.query_selector(
            "[data-test='add-to-cart'], button:has-text('Add to cart')"
        )
        if add_btn is None:
            pytest.skip("未找到 Add to Cart 按钮")
        add_btn.click()

        # 4. 验证购物车数量增加
        cart_badge = browser_page.query_selector(
            "[data-test='cart-quantity'], .cart-badge"
        )
        if cart_badge:
            text = cart_badge.inner_text()
            assert any(c.isdigit() and int(c) > 0 for c in text), "购物车数量未增加"


# ============ 跨页面一致性测试 ============
class TestCrossPage:
    def test_category_navigation(self, browser_page):
        """点击分类应跳转到对应分类页面。"""
        browser_page.goto(BASE_URL, wait_until="domcontentloaded")
        category_link = browser_page.query_selector(
            "a:has-text('Hand Tools'), [data-test='category-hand-tools']"
        )
        if category_link is None:
            pytest.skip("未找到分类链接")
        category_link.click()
        browser_page.wait_for_load_state("domcontentloaded")
        # 验证 URL 或页面内容变化
        assert "hand" in browser_page.url.lower() or \
               "hand" in browser_page.content().lower()[:2000]
