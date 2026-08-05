"""性能测试 —— Locust 压测脚本。

被测对象:Practice Software Testing 网站 + 本地 AI 服务

运行方式:
    locust -f tests/performance/locustfile.py --headless \
           -u 20 -r 2 --run-time 60s \
           --host https://practicesoftwaretesting.com

面试讲点:
1. 渐进式加压:ramp-up 控制并发增长速率,模拟真实流量
2. 分场景压测:只读接口 vs 写接口,得出不同 SLA
3. 关注 P95/P99 而非平均值,识别长尾延迟
4. 性能基线:每次发版对比基线,发现退化
"""
from locust import HttpUser, task, between, tag


class WebsiteVisitor(HttpUser):
    """模拟网站访客行为。

    host 通过 --host 参数传入,默认 https://practicesoftwaretesting.com
    """
    wait_time = between(1, 3)  # 每个用户请求间隔 1-3 秒

    @tag("browse")
    @task(3)
    def browse_products(self):
        """浏览产品列表(高频)。"""
        with self.client.get(
            "/api/products", name="GET /api/products",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"状态码 {resp.status_code}")

    @tag("browse")
    @task(2)
    def view_product_detail(self):
        """查看产品详情(中频)。"""
        with self.client.get(
            "/api/products/1", name="GET /api/products/{id}",
            catch_response=True,
        ) as resp:
            if resp.status_code in (200, 404):
                resp.success()
            else:
                resp.failure(f"状态码 {resp.status_code}")

    @tag("search")
    @task(1)
    def search_products(self):
        """搜索产品(低频)。"""
        with self.client.get(
            "/api/products?search=hammer",
            name="GET /api/products?search=",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"状态码 {resp.status_code}")

    @tag("home")
    @task(1)
    def load_homepage(self):
        """加载首页(低频,体积大)。"""
        with self.client.get(
            "/", name="GET / (homepage)",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200 and len(resp.text) > 1000:
                resp.success()
            else:
                resp.failure("首页加载异常")


class AIChatUser(HttpUser):
    """模拟 AI 问答用户 —— 压测本地 AI 服务。

    使用时:host 改为 http://127.0.0.1:8000
    """
    wait_time = between(2, 5)  # AI 调用较慢,间隔更长
    weight = 1  # 与网站访客按 1:3 比例混合

    questions = [
        "什么是软件测试?",
        "请解释 pytest 的 fixture。",
        "什么是回归测试?",
        "HTTP 404 是什么意思?",
    ]

    @tag("ai")
    @task
    def ask_question(self):
        """调用 AI 问答接口。"""
        import random
        q = random.choice(self.questions)
        with self.client.post(
            "/api/chat",
            json={"question": q},
            name="POST /api/chat",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                data = resp.json()
                if data.get("answer"):
                    resp.success()
                else:
                    resp.failure("AI 返回空答案")
            else:
                resp.failure(f"AI 接口状态码 {resp.status_code}")
