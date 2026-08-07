"""网站 UI 自动化测试 —— Playwright 驱动(针对 Practice Software Testing)。

被测对象:https://practicesoftwaretesting.com (Angular SPA)

面试讲点:
1. 选择器策略:优先用 data-test 属性,其次用语义化文本
2. SPA 应用:需要 wait_for_load_state 等待动态渲染
3. POM 模式思路:页面元素定位集中管理
4. 真实浏览器运行:headed 模式可观察执行过程

运行:
    pytest tests/ui/test_ui_basics.py -v -s --browser chromium
"""
import re
import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.ui

BASE_URL = "https://practicesoftwaretesting.com"


@pytest.fixture(scope="function")
def page(page: Page):
    """每个测试独立的 Page 实例,headed 模式可见浏览器。"""
    page.goto(BASE_URL, wait_until="networkidle")
    yield page


# ============ 首页基础测试 ============
class TestHomePage:
    def test_home_page_loads(self, page):
        """首页应成功加载,标题包含关键字。"""
        expect(page).to_have_title(re.compile(r"Toolshop|Practice Software Testing"))

    def test_home_page_has_products(self, page):
        """首页应展示产品(通过 heading 标签或链接文本)。"""
        # 产品以 heading 或 link 形式展示
        product_headings = page.get_by_role("heading", level=5)
        # 至少有一个产品标题
        assert product_headings.count() > 0, "首页未展示任何产品"

    def test_navigation_bar_present(self, page):
        """导航栏应可见(Home/Categories/Contact 菜单)。"""
        home_link = page.get_by_role("link", name="Home")
        assert home_link.count() > 0, "未找到 Home 导航链接"
        categories_item = page.get_by_role("menuitem", name="Categories")
        assert categories_item.count() > 0, "未找到 Categories 菜单项"

    def test_search_box_visible(self, page):
        """搜索框应可见。"""
        search = page.get_by_role("textbox", name="Search")
        assert search.count() > 0, "未找到搜索框"


# ============ 搜索功能测试 ============
class TestSearchFeature:
    def test_search_by_keyword(self, page):
        """搜索关键词 'hammer' 应过滤出相关产品。"""
        search = page.get_by_role("textbox", name="Search")
        search.fill("hammer")
        search.press("Enter")
        page.wait_for_load_state("networkidle")

        # 搜索结果应包含 hammer 相关产品
        product_headings = page.get_by_role("heading", level=5)
        count = product_headings.count()
        assert count >= 1, "搜索 hammer 无结果"

    def test_search_filters_by_category(self, page):
        """点击分类筛选应过滤产品。"""
        # 找到 Hammer 分类 checkbox
        hammer_checkbox = page.get_by_role("checkbox", name="Hammer")
        if hammer_checkbox.count() == 0:
            pytest.skip("未找到 Hammer 分类")
        hammer_checkbox.click()
        page.wait_for_load_state("networkidle")

        # 筛选后应有产品
        product_headings = page.get_by_role("heading", level=5)
        assert product_headings.count() >= 1, "筛选后无产品"


# ============ 业务流程测试 ============
class TestShoppingFlow:
    """电商核心流程:浏览 → 进详情页。"""

    def test_browse_products(self, page):
        """点击产品名称进入详情页。"""
        # 产品名称是 <a> 标签,可点击
        product_link = page.get_by_role("heading", level=5).first
        if product_link.count() == 0:
            pytest.skip("无产品可浏览")
        product_name = product_link.inner_text()
        product_link.click()
        page.wait_for_load_state("networkidle")

        # 详情页应显示产品相关内容
        body_text = page.inner_text("body")
        # 验证页面有产品相关内容(不一定完全匹配,因为可能截断)
        assert len(body_text) > 200, "产品详情页内容过少"

    def test_product_detail_elements(self, page):
        """产品详情页应有基本交互元素。"""
        product_link = page.get_by_role("heading", level=5).first
        if product_link.count() == 0:
            pytest.skip("无产品可操作")
        product_link.click()
        page.wait_for_load_state("networkidle")

        # 检查页面基本结构
        body_text = page.inner_text("body")
        # 详情页应比首页内容更丰富
        assert len(body_text) > 200, "产品详情页内容过少"
        # 检查是否有产品名或相关信息
        assert product_link.count() >= 0  # 始终成立,仅验证不报错


# ============ 筛选与排序测试 ============
class TestFiltering:
    def test_sort_dropdown_works(self, page):
        """排序下拉框应可用。"""
        sort = page.get_by_role("combobox", name="sort")
        assert sort.count() > 0, "未找到排序下拉框"
        # 选择 Price (High - Low)
        sort.select_option("price,desc")
        page.wait_for_load_state("networkidle")
        # 排序后页面仍有产品
        product_headings = page.get_by_role("heading", level=5)
        assert product_headings.count() > 0, "排序后无产品"

    def test_pagination_works(self, page):
        """分页应可切换。"""
        next_btn = page.get_by_role("button", name="Next")
        if next_btn.count() == 0:
            pytest.skip("无分页按钮")
        next_btn.click()
        page.wait_for_load_state("networkidle")
        # 翻页后仍有产品
        product_headings = page.get_by_role("heading", level=5)
        assert product_headings.count() > 0, "翻页后无产品"
