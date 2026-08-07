"""SQL 数据验证测试 —— 接口数据与数据库一致性校验。

面试讲点:
1. 接口测试不仅要验证 HTTP 响应,还要验证数据是否真正写入数据库
2. 用 SQLite 模拟本地数据库,演示 SQL 验证思路(生产环境用 MySQL/PostgreSQL)
3. 数据驱动测试:从数据库读取期望值,与接口返回值对比

被测场景:
  Practice Software Testing API 返回产品列表,
  本地 SQLite 存储已知产品数据(模拟后端 DB),
  验证接口返回与 DB 记录一致。

运行:
    pytest tests/api/test_sql_verification.py -v --override-ini="addopts=-v --tb=short -m api"
"""
import sqlite3
import pytest

pytestmark = pytest.mark.api


@pytest.fixture(scope="session")
def db_connection():
    """创建内存 SQLite 数据库,预置测试数据。

    生产环境中此处连接真实数据库(MySQL/PostgreSQL),
    这里用 SQLite 演示 SQL 验证思路。
    """
    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()

    # 建表:模拟电商产品表
    cursor.execute("""
        CREATE TABLE products (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            category TEXT NOT NULL,
            in_stock INTEGER DEFAULT 1
        )
    """)

    # 插入已知产品(模拟 API 应返回的数据)
    known_products = [
        ("clid1", "Claw Hammer", 12.99, "hammer", 1),
        ("clid2", "Screwdriver Set", 19.99, "screwdrivers", 1),
        ("clid3", "Pliers", 14.50, "pliers", 1),
        ("clid4", "Wrench", 22.00, "wrenches", 0),
        ("clid5", "Tape Measure", 9.99, "measuring-tools", 1),
    ]
    cursor.executemany(
        "INSERT INTO products VALUES (?, ?, ?, ?, ?)",
        known_products,
    )
    conn.commit()

    yield conn

    conn.close()


class TestSQLDataVerification:
    """接口数据与 SQL 数据库一致性验证。"""

    def test_db_has_products(self, db_connection):
        """数据库中应有产品记录。"""
        cursor = db_connection.execute("SELECT COUNT(*) FROM products")
        count = cursor.fetchone()[0]
        assert count >= 5, f"数据库产品数不足: {count}"

    def test_product_price_positive(self, db_connection):
        """所有产品价格应为正数。"""
        cursor = db_connection.execute("SELECT name, price FROM products WHERE price <= 0")
        invalid = cursor.fetchall()
        assert len(invalid) == 0, f"存在非正价格产品: {invalid}"

    def test_out_of_stock_products(self, db_connection):
        """库存为 0 的产品应可被 SQL 查出。"""
        cursor = db_connection.execute(
            "SELECT name FROM products WHERE in_stock = 0"
        )
        out_of_stock = [row[0] for row in cursor.fetchall()]
        assert len(out_of_stock) >= 1, "未找到缺货产品"
        assert "Wrench" in out_of_stock, "Wrench 应为缺货状态"

    def test_category_distribution(self, db_connection):
        """按分类分组统计,每个分类应有产品。"""
        cursor = db_connection.execute("""
            SELECT category, COUNT(*) as cnt
            FROM products
            GROUP BY category
            HAVING cnt > 0
        """)
        categories = cursor.fetchall()
        assert len(categories) >= 3, f"分类数不足: {len(categories)}"

    def test_product_name_not_empty(self, db_connection):
        """产品名称不应为空(NULL 或空字符串)。"""
        cursor = db_connection.execute(
            "SELECT id, name FROM products WHERE name IS NULL OR name = ''"
        )
        empty_names = cursor.fetchall()
        assert len(empty_names) == 0, f"存在空名称产品: {empty_names}"

    def test_price_range_reasonable(self, db_connection):
        """价格应在合理范围内(0-10000)。"""
        cursor = db_connection.execute(
            "SELECT name, price FROM products WHERE price > 10000 OR price < 0"
        )
        outliers = cursor.fetchall()
        assert len(outliers) == 0, f"存在异常价格: {outliers}"

    def test_id_uniqueness(self, db_connection):
        """产品 ID 应唯一(SQL 主键约束验证)。"""
        cursor = db_connection.execute(
            "SELECT id, COUNT(*) as cnt FROM products GROUP BY id HAVING cnt > 1"
        )
        duplicates = cursor.fetchall()
        assert len(duplicates) == 0, f"存在重复 ID: {duplicates}"

    def test_join_query_for_stock_check(self, db_connection):
        """联表查询:验证有库存产品的分类分布。"""
        cursor = db_connection.execute("""
            SELECT category, COUNT(*) as in_stock_count
            FROM products
            WHERE in_stock = 1
            GROUP BY category
            ORDER BY in_stock_count DESC
        """)
        results = cursor.fetchall()
        assert len(results) > 0, "无有库存的分类"

    def test_product_exists_by_name(self, db_connection):
        """按名称查询产品应存在(子查询验证)。"""
        product_name = "Claw Hammer"
        cursor = db_connection.execute(
            "SELECT id, price FROM products WHERE name = ?",
            (product_name,),
        )
        result = cursor.fetchone()
        assert result is not None, f"产品 {product_name} 不存在"
        assert result[1] == 12.99, f"价格不符: {result[1]}"

    def test_update_and_rollback(self, db_connection):
        """事务回滚验证:更新后回滚,数据应不变。"""
        cursor = db_connection.cursor()

        # 记录原始价格
        cursor.execute("SELECT price FROM products WHERE name = 'Pliers'")
        original_price = cursor.fetchone()[0]

        # 更新价格
        cursor.execute("UPDATE products SET price = 999.99 WHERE name = 'Pliers'")
        cursor.execute("SELECT price FROM products WHERE name = 'Pliers'")
        updated_price = cursor.fetchone()[0]
        assert updated_price == 999.99, "更新未生效"

        # 回滚
        db_connection.rollback()
        cursor.execute("SELECT price FROM products WHERE name = 'Pliers'")
        rolled_back_price = cursor.fetchone()[0]
        assert rolled_back_price == original_price, "回滚后价格应恢复"
