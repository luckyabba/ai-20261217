"""문제 1 상품 목록 — 회귀 테스트(지킬 기능: 고치기 전후 모두 통과).

맞다고 볼 값은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않는다.
테스트 이름의 첫 토막(test_r4_…)이 검증 기준(harness/CONTRACT-1.md)의 번호다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

LIST = "/products/"
RATING_HEAD = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


def list_rows(client, url=LIST):
    return read_rows(client.get(url).content)


def detail_rating(client, slug):
    html = client.get(f"/products/{slug}/").content.decode("utf-8")
    found = RATING_HEAD.search(html)
    return " ".join(found.group(1).split()) if found else None


class ProductListFeatureTest(TestCase):
    # ---------------------------------------------------------------- R1
    # 판매 중인 상품만 목록에 보인다
    def test_r1_inactive_hidden(self):
        # 입력: 판매 중 3개 + 판매 중지 1개 → 정답: 3줄(판매 중지 상품은 없다)
        cake = make_category("케이크", "cake", 1)
        for name in ("가 롤", "나 롤", "다 롤"):
            make_product(name, cake)
        make_product("라 롤", cake, is_active=False)
        rows = list_rows(self.client)
        self.assertEqual(names(rows), ["가 롤", "나 롤", "다 롤"],
                         f"판매 중 3개 + 판매 중지 1개 → 목록 {len(rows)}줄 {names(rows)} (3줄이어야 한다)")

    # 판매 중인 상품만 목록에 보인다
    def test_r1_category_filter_active_only(self):
        # 입력: 케이크 판매 중 2개 + 중지 1개, 식빵 판매 중 1개 → 케이크를 고르면 케이크 판매 중 2줄만
        cake = make_category("케이크", "cake", 1)
        bread = make_category("식빵", "bread", 2)
        make_product("녹차 롤", cake)
        make_product("호두 롤", cake)
        make_product("딸기 롤", cake, is_active=False)
        make_product("우유 식빵", bread)
        rows = list_rows(self.client, "/products/?category=cake")
        self.assertEqual(names(rows), ["녹차 롤", "호두 롤"],
                         f"종류 케이크 → {len(rows)}줄 {names(rows)} (판매 중 케이크 2줄이어야 한다)")

    # ---------------------------------------------------------------- R2
    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_then_name(self):
        # 입력: 케이크(1) 「호두 롤」 「녹차 롤」, 식빵(2) 「우유 식빵」 → 녹차 롤, 호두 롤, 우유 식빵
        # 식빵 종류와 「호두 롤」을 먼저 만들어, 등록 순서 · 이름 순서만으로는 맞출 수 없게 한다
        bread = make_category("식빵", "bread", 2)
        cake = make_category("케이크", "cake", 1)
        make_product("우유 식빵", bread)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        got = names(list_rows(self.client))
        self.assertEqual(got, ["녹차 롤", "호두 롤", "우유 식빵"], f"나열 순서 {got}")

    # ---------------------------------------------------------------- R3
    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_rule_example_five(self):
        # 입력: 재료 5개(호두, 버터, 밀가루, 설탕, 달걀 — 넣은 순서) → 「달걀, 밀가루, 버터 외 2개」
        cake = make_category("케이크", "cake", 1)
        make_product("재료 다섯", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        got = by_name(list_rows(self.client))["재료 다섯"]["ingredients"]
        self.assertEqual(got, "달걀, 밀가루, 버터 외 2개", f"재료 5개 → 「{got}」")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_limit_boundary(self):
        # 경계 양쪽: 4개 → 외 1개 / 3개 → 외 없음 / 2개 / 0개. 4개 상품을 먼저 만들어 재료가 넣은 순서대로 등록되게 한다
        cake = make_category("케이크", "cake", 1)
        make_product("재료 넷", cake, ingredients=["호두", "버터", "밀가루", "설탕"])
        make_product("재료 셋", cake, ingredients=["호두", "버터", "밀가루"])
        make_product("재료 둘", cake, ingredients=["호두", "버터"])
        make_product("재료 없음", cake)
        rows = by_name(list_rows(self.client))
        expected = {"재료 넷": "밀가루, 버터, 설탕 외 1개", "재료 셋": "밀가루, 버터, 호두",
                    "재료 둘": "버터, 호두", "재료 없음": ""}
        got = {name: rows[name]["ingredients"] for name in expected}
        self.assertEqual(got, expected, f"재료 4개 · 3개 · 2개 · 0개 → {got}")

    # ---------------------------------------------------------------- R4
    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_open_stores_only(self):
        # 입력: 본점 3 + 강남점 4 + 수원점(휴업) 10 → 「7개」. 재료 · 리뷰도 여럿 달아 재고와 리뷰를 한꺼번에 묶는 실수도 잡는다
        cake = make_category("케이크", "cake", 1)
        main, gangnam, suwon = make_store("본점"), make_store("강남점"), make_store("수원점", is_open=False)
        make_product("재고 합산", cake, ingredients=["호두", "버터", "밀가루"],
                     stocks=[(main, 3), (gangnam, 4), (suwon, 10)], reviews=[4, 5, (1, True)])
        got = by_name(list_rows(self.client))["재고 합산"]["stock"]
        self.assertEqual(got, "7개", f"본점 3 + 강남점 4 + 수원점(휴업) 10 → 「{got}」 (7개여야 한다)")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_sold_out_boundary(self):
        # 경계 양쪽: 영업 매장 1개 → 「1개」 / 영업 매장 0개 → 「품절」 / 영업 0 + 휴업 5 → 「품절」 / 재고 기록 없음 → 「품절」
        cake = make_category("케이크", "cake", 1)
        open_store, closed = make_store("본점"), make_store("수원점", is_open=False)
        make_product("재고 하나", cake, stocks=[(open_store, 1)])
        make_product("재고 영", cake, stocks=[(open_store, 0)])
        make_product("휴업만", cake, stocks=[(open_store, 0), (closed, 5)])
        make_product("재고 기록 없음", cake)
        rows = by_name(list_rows(self.client))
        expected = {"재고 하나": "1개", "재고 영": "품절", "휴업만": "품절", "재고 기록 없음": "품절"}
        got = {name: rows[name]["stock"] for name in expected}
        self.assertEqual(got, expected, f"영업 재고 1개 · 0개 · 영업 0 + 휴업 5 · 기록 없음 → {got}")

    # ---------------------------------------------------------------- R5
    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_rounding(self):
        # 입력: 보이는 4,4,5,4 + 숨김 1 → 4.25 → 「4.3 (4)」 (규칙의 반올림: 5 이상 올림)
        #       보이는 5,5,4,4,4,4,4,4,4 → 38 ÷ 9 = 4.22… → 「4.2 (9)」 (둘째 자리 2는 버림)
        #       보이는 4,5 + 숨김 1 → 4.5 → 「4.5 (2)」
        cake = make_category("케이크", "cake", 1)
        make_product("별점 사점이오", cake, reviews=[4, 4, 5, 4, (1, True)])
        make_product("별점 사점이이", cake, reviews=[5, 5, 4, 4, 4, 4, 4, 4, 4])
        make_product("별점 사점오", cake, reviews=[4, 5, (1, True)])
        rows = by_name(list_rows(self.client))
        expected = {"별점 사점이오": "4.3 (4)", "별점 사점이이": "4.2 (9)", "별점 사점오": "4.5 (2)"}
        got = {name: rows[name]["rating"] for name in expected}
        self.assertEqual(got, expected, f"목록의 별점 → {got}")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_no_visible_review(self):
        # 입력: 리뷰 없음 → 「리뷰 없음」 / 숨김 리뷰만 → 「리뷰 없음」 / 보이는 리뷰 1개 → 「5.0 (1)」
        cake = make_category("케이크", "cake", 1)
        make_product("리뷰 없음", cake)
        make_product("숨김만", cake, reviews=[(3, True)])
        make_product("리뷰 하나", cake, reviews=[5])
        rows = by_name(list_rows(self.client))
        expected = {"리뷰 없음": "리뷰 없음", "숨김만": "리뷰 없음", "리뷰 하나": "5.0 (1)"}
        got = {name: rows[name]["rating"] for name in expected}
        self.assertEqual(got, expected, f"리뷰 없음 · 숨김만 · 보이는 리뷰 1개 → {got}")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_detail_rating_head(self):
        # 상품 상세의 리뷰 머리도 같은 별점: 4.25 → 「4.3 (4)」 / 보이는 리뷰 없음 → 「리뷰 없음」
        cake = make_category("케이크", "cake", 1)
        make_product("상세 별점", cake, slug="detail-rating", reviews=[4, 4, 5, 4, (1, True)])
        make_product("상세 숨김만", cake, slug="detail-hidden", reviews=[(3, True)])
        got = {"detail-rating": detail_rating(self.client, "detail-rating"),
               "detail-hidden": detail_rating(self.client, "detail-hidden")}
        expected = {"detail-rating": "4.3 (4)", "detail-hidden": "리뷰 없음"}
        self.assertEqual(got, expected, f"상품 상세의 리뷰 머리 별점 → {got}")

    # ---------------------------------------------------------------- R6
    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_link_to_detail(self):
        # 입력: slug가 cake-001 → 상품명 링크가 /products/cake-001/, 그 주소를 열면 그 상품이 나온다
        cake = make_category("케이크", "cake", 1)
        make_product("링크 시험", cake, slug="cake-001")
        row = by_name(list_rows(self.client))["링크 시험"]
        self.assertEqual(row["href"], "/products/cake-001/", f"상품명 링크 → {row['href']}")
        page = self.client.get(row["href"])
        self.assertContains(page, "링크 시험")

    # ---------------------------------------------------------------- R7
    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_change_shows_next_request(self):
        # 입력: 본점 3 + 강남점 4 → 「7개」, 본점을 8로 바꾼 뒤 새로 고침 → 「12개」(8 + 4)
        cake = make_category("케이크", "cake", 1)
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("재고 변경", cake, stocks=[(main, 3), (gangnam, 4)])
        before = by_name(list_rows(self.client))["재고 변경"]["stock"]
        Stock.objects.filter(product=product, store=main).update(quantity=8)
        after = by_name(list_rows(self.client))["재고 변경"]["stock"]
        self.assertEqual((before, after), ("7개", "12개"), f"재고를 바꾸기 전 「{before}」 → 바꾼 뒤 「{after}」 (12개여야 한다)")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_review_change_shows_next_request(self):
        # 입력: 보이는 리뷰 4 하나 → 「4.0 (1)」, 별점 5 리뷰를 더한 뒤 새로 고침 → 「4.5 (2)」
        cake = make_category("케이크", "cake", 1)
        product = make_product("리뷰 변경", cake, reviews=[4])
        before = by_name(list_rows(self.client))["리뷰 변경"]["rating"]
        Review.objects.create(product=product, rating=5)
        after = by_name(list_rows(self.client))["리뷰 변경"]["rating"]
        self.assertEqual((before, after), ("4.0 (1)", "4.5 (2)"), f"리뷰를 더하기 전 「{before}」 → 더한 뒤 「{after}」 (4.5 (2)여야 한다)")
