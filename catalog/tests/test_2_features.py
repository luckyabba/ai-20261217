"""문제 2 골드 회원가 — 회귀 테스트(지킬 기능: 고치기 전후 모두 통과).

맞다고 볼 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않는다.
테스트 이름의 첫 토막(test_p2_…)이 검증 기준(harness/CONTRACT-2.md)의 번호다.
장바구니 단가가 어긋나는 골드 금액(3,915 → 3,910 vs 3,920)은 알려진 버그라 재현 테스트(C1)가 맡는다.
그래서 정가 4,350원의 골드 행은 장바구니 단가를 확인하지 않고, 목록 · 상세 · 주문 화면으로 지킨다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _text, screen_prices, set_tier


def won(amount):
    return f"{amount:,}원"


class MemberPriceFeatureTest(TestCase):
    def setUp(self):
        self.bread = make_category("식빵", "bread", 1)

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_sees_list_price(self):
        # Given: 정가 4,350원 · 2,995원 상품 둘과, 정답 데이터셋 한 줄 = 한 행 (등급 · 정가 · 수량 → 화면에 보일 값)
        make_product("호두 깜빠뉴", self.bread, price=4350, slug="basic-4350")
        make_product("소금 빵", self.bread, price=2995, slug="basic-2995")
        rows = [
            # 정가 4,350원 상품을 일반 등급으로 → 4,350원
            ("basic-4350", 4350, "basic", 2,
             {"list": "4,350원", "detail": "4,350원", "cart_unit": "4,350원", "order_unit": "4,350원", "banner": ""}),
            # 같은 상품을 골드 등급으로 → 3,910원 (장바구니 단가는 C1이 맡는다)
            ("basic-4350", 4350, "gold", 2,
             {"list": "3,910원", "detail": "3,910원", "order_unit": "3,910원"}),
            # 일반 등급, 정가 2,995원 상품 3개 → 단가 2,995원 · 줄 금액 8,985원(2,995 × 3) · 배너 없음
            ("basic-2995", 2995, "basic", 3,
             {"cart_unit": "2,995원", "cart_line": "8,985원", "order_unit": "2,995원", "order_total": "8,985원", "banner": ""}),
        ]
        for slug, price, tier, quantity, expected in rows:
            with self.subTest(price=price, tier=tier, quantity=quantity):
                # When: 제공 도구로 등급 선택 → 목록 → 상세 → 장바구니 → 주문 화면을 연다
                seen = screen_prices(self.client, slug, quantity=quantity, tier=tier)
                # Then: 화면에 보이는 금액 · 문구를 확인한다
                for screen, value in expected.items():
                    self.assertEqual(seen[screen], value,
                                     f"{tier} 정가 {won(price)} × {quantity}개: {screen} 화면 {seen[screen]!r} ({value!r}이어야 한다)")

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_floors_to_10won(self):
        # Given: 정답 데이터셋 한 줄 = 한 행 (정가 → 골드 회원가). 할인율 10%: 정가 × 90 ÷ 100, 10원 미만 버림
        rows = [
            ("floor-4350", 4350, 3910),  # 4,350 × 90 ÷ 100 = 3,915 → 3,910 (버릴 끝자리가 있다)
            ("floor-5000", 5000, 4500),  # 5,000 × 90 ÷ 100 = 4,500 → 4,500 (버릴 끝자리가 없다)
        ]
        for slug, price, expected in rows:
            with self.subTest(price=price):
                make_product(slug, self.bread, price=price, slug=slug)
                # When: 골드 등급으로 1개를 담아 목록 → 상세 → 주문까지 연다
                seen = screen_prices(self.client, slug, quantity=1, tier="gold")
                # Then: 목록 · 상세 · 주문 완료 단가가 규칙으로 계산한 값이다
                for screen in ("list", "detail", "order_unit"):
                    self.assertEqual(seen[screen], won(expected),
                                     f"골드 정가 {won(price)}: {screen} 화면 {seen[screen]!r} ({won(expected)}이어야 한다)")
        # 끝자리가 없는 정가는 장바구니도 같다(끝자리가 있는 정가의 장바구니는 C1이 맡는다)
        self.assertEqual(seen["cart_unit"], "4,500원", f"골드 정가 5,000원: 장바구니 단가 {seen['cart_unit']!r} (4,500원이어야 한다)")

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_and_order_total(self):
        # Given: 정답 데이터셋 — 회원가 3,910원 상품(정가 4,350원)과 회원가 4,500원 상품(정가 5,000원)
        walnut = make_product("호두 깜빠뉴", self.bread, price=4350, slug="line-4350")
        butter = make_product("버터 식빵", self.bread, price=5000, slug="line-5000")
        # 골드 주문, 회원가 3,910원 상품 2개 → 줄 금액 7,820원 (3,910 × 2). 한 줄짜리 주문이라 주문 금액이 곧 줄 금액이다
        with self.subTest(case="3,910원 × 2"):
            # When: 골드로 2개를 담아 주문한다
            seen = screen_prices(self.client, walnut.slug, quantity=2, tier="gold")
            # Then: 주문 완료 화면의 금액
            self.assertEqual(seen["order_total"], won(3910 * 2), f"줄 금액 {seen['order_total']!r} (7,820원이어야 한다)")
        # 골드 주문, 3,910원 2개 + 4,500원 1개 → 주문 금액 12,320원 (7,820 + 4,500)
        with self.subTest(case="3,910원 2개 + 4,500원 1개"):
            # When: 골드로 두 상품을 담아 주문한다
            set_tier(self.client, "gold")
            self.client.post("/cart/clear/")
            self.client.post(f"/cart/add/{walnut.slug}/", {"quantity": 2})
            self.client.post(f"/cart/add/{butter.slug}/", {"quantity": 1})
            order_page = self.client.post("/order/", follow=True).content.decode("utf-8")
            # Then: 주문 완료 화면의 주문 금액
            self.assertEqual(_text(order_page, "order-total"), won(3910 * 2 + 4500),
                             f"주문 금액 {_text(order_page, 'order-total')!r} (12,320원이어야 한다)")

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-002
    def test_p3_cart_line_and_total(self):
        # Given: 체크리스트 밖 보강 — 장바구니 경로의 줄 금액 · 합계. 끝자리가 없는 정가로 만들어(C1과 겹치지 않게) 골드 5,000원 × 2
        make_product("버터 식빵", self.bread, price=5000, slug="cart-5000")
        # When: 골드로 2개를 담아 장바구니를 열고 주문한다 (회원가 4,500원 = 5,000 × 90 ÷ 100)
        seen = screen_prices(self.client, "cart-5000", quantity=2, tier="gold")
        # Then: 줄 금액 = 4,500 × 2 = 9,000원, 합계 = 줄 금액 하나 = 9,000원
        self.assertEqual(seen["cart_line"], "9,000원", f"장바구니 줄 금액 {seen['cart_line']!r} (9,000원이어야 한다)")
        self.assertEqual(seen["cart_total"], "9,000원", f"장바구니 합계 {seen['cart_total']!r} (9,000원이어야 한다)")
        self.assertEqual(seen["order_total"], "9,000원", f"주문 금액 {seen['order_total']!r} (9,000원이어야 한다)")

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_rate_matches_applied_rate(self):
        # Given: 할인율 10%인 골드 등급 → 「골드 회원 10% 할인」
        make_product("호두 깜빠뉴", self.bread, price=4350, slug="banner-4350")
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 10}):
            # When: 골드로 상품 상세를 열고(제공 도구), 배너가 있는 다른 화면도 연다
            seen = screen_prices(self.client, "banner-4350", quantity=1, tier="gold")
            pages = {"홈": "/", "상품 목록": "/products/", "장바구니": "/cart/"}
            banners = {name: _text(self.client.get(url).content.decode("utf-8"), "member-banner") for name, url in pages.items()}
        # Then: 모든 화면의 배너 문구가 적용 할인율 10%와 같다
        self.assertEqual(seen["banner"], "골드 회원 10% 할인", f"상품 상세 배너 {seen['banner']!r}")
        for name, text in banners.items():
            with self.subTest(screen=name):
                self.assertEqual(text, "골드 회원 10% 할인", f"{name} 배너 {text!r} (「골드 회원 10% 할인」이어야 한다)")
