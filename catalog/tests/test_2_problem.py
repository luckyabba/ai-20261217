"""문제 2 골드 회원 금액이 화면마다 다르다 — 재현 테스트(고치기 전에는 실패가 정상, 고친 뒤 통과).

테스트 이름의 첫 토막(test_c1_… · test_g1_… · test_g2_…)이 검증 기준(harness/CONTRACT-2.md)의 번호다.
맞다고 볼 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 지금 장바구니 단가(3,920원)를 정답으로 옮겨 적지 않는다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class MemberPriceProblemTest(TestCase):
    def setUp(self):
        bread = make_category("식빵", "bread", 1)
        make_product("호두 깜빠뉴", bread, price=4350, slug="walnut-campagne")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (재현) (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_equals_detail_price(self):
        # Given: 골드 등급, 호두 깜빠뉴(정가 4,350원) 2개. 규칙: 4,350 × 90 ÷ 100 = 3,915 → 3,910원, 2개 = 7,820원
        # When: 제공 도구로 상세 → 장바구니 → 주문 화면을 연다
        seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")
        # Then: 장바구니 단가 = 상세 회원가, 장바구니 합계 = 주문 금액
        self.assertEqual(seen["cart_unit"], seen["detail"],
                         f"장바구니 단가 {seen['cart_unit']} · 상세 회원가 {seen['detail']} (같아야 한다)")
        self.assertEqual(seen["cart_total"], seen["order_total"],
                         f"장바구니 합계 {seen['cart_total']} · 주문 금액 {seen['order_total']} (같아야 한다)")

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (재현) (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_rate_setting_reaches_all_screens(self):
        # Given: 테스트 안에서만 할인율을 15%로 덮어쓴다 (규칙: 4,350 × 85 ÷ 100 = 3,697.5 → 3,690원)
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            # When: 골드로 호두 깜빠뉴 2개를 담아 다섯 화면을 연다
            seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")
        # Then: 목록 · 상세 · 장바구니 · 주문 · 헤더 배너 모두 15%를 따른다(5/5)
        report = follow_report(seen)
        following = sum(ok for ok, _ in report.values())
        self.assertEqual(following, len(report), describe_follow(report))

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (재현) (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_rate_read_once_no_hardcoding(self):
        # Given: 앱 코드(catalog/ 의 .py · templates/ 의 .html)
        # When: 설정 참조와 하드코딩 위치를 센다
        found = source_report()
        # Then: 설정 참조 1곳, 하드코딩 0곳
        self.assertEqual(len(found["setting_reads"]), 1, f"설정 참조 {len(found['setting_reads'])}곳 (1곳이어야 한다): {found['setting_reads']}")
        self.assertEqual(found["literals"], [], f"하드코딩 {len(found['literals'])}곳 (0곳이어야 한다): {found['literals']}")
