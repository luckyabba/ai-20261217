"""문제 1 상품 목록 — 재현 테스트(고치기 전에는 실패가 정상, 고친 뒤 통과)."""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_category, make_products, make_store

MAX_QUERIES = 8  # 고친 뒤에도 쿼리가 이 수를 넘지 않는다(검증 기준 G1)


class ProductListQueryTest(TestCase):
    def count_queries(self):
        with CaptureQueriesContext(connection) as captured:
            self.client.get("/products/")
        return len(captured.captured_queries)

    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_independent_of_product_count(self):
        category = make_category("대량", "bulk", display_order=99)
        stores = [make_store(), make_store(), make_store(is_open=False)]
        make_products(5, category, stores)
        self.client.get("/products/")  # 처음 한 번은 쿼리 수를 재지 않고 비워 둔다
        few = self.count_queries()
        make_products(20, category, stores)  # 합쳐서 25개
        many = self.count_queries()
        self.assertEqual(few, many, f"상품 5개 → 쿼리 {few}개, 상품 25개 → 쿼리 {many}개({many - few}개 증가)")
        self.assertLessEqual(many, MAX_QUERIES, f"상품 25개 → 쿼리 {many}개 (최대 {MAX_QUERIES}개여야 한다)")
