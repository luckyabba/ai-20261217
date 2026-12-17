"""문제 3 픽업 예약 — 재현 테스트(고치기 전에는 실패가 정상, 고친 뒤 통과).

C1 · C2는 지금 틀린 알려진 버그다. 맞다고 볼 값은 업무 규칙(docs/rules-3.md)으로 계산한 값이다.
공통 조건: 본점 08:00~20:00 · 월요일 휴무 · 호두 깜빠뉴 하루 한도 12개 · 지금 = 2026-12-01(화) 14:00 서울 시각.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"


class PickupProblemTest(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread", 1), price=4500, slug=SLUG)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)

    # 기능: 휴무 요일에는 거절하고 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday_rejected_other_weekday_accepted(self):
        with frozen_now(NOW):
            # Given: 본점은 월요일 휴무. 12-07(월) 11:00 · 12-06(일) 11:00
            # When: 월요일에 2개 예약
            monday = reserve(self.client, self.store, SLUG, 2, "2026-12-07", "11:00")
            counts_after_monday = saved_counts()
            # When: 일요일에 2개 예약
            sunday = reserve(self.client, self.store, SLUG, 2, "2026-12-06", "11:00")
        # Then: 월요일은 휴무 안내로 거절 · 저장 0건, 일요일은 예약 완료
        with self.subTest(day="월요일"):
            self.assertEqual(monday["message"], "선택한 날(월요일)은 본점 휴무일입니다.",
                             f"월요일 픽업 → {monday['message']!r} (휴무 안내로 거절해야 한다)")
            self.assertEqual(counts_after_monday, {"reservations": 0, "notifications": 0})
        with self.subTest(day="일요일"):
            self.assertTrue(sunday["ok"], f"일요일 픽업 → {sunday['message']!r} (예약 완료여야 한다)")

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_counts_all_times_of_the_day(self):
        with frozen_now(NOW):
            # Given: 한도 12개, 12-02 11:00에 이미 10개
            first = reserve(self.client, self.store, SLUG, 10, "2026-12-02", "11:00")
            self.assertTrue(first["ok"], f"준비: 10개 예약 → {first['message']!r}")
            # When: 12:00에 3개(10 + 3 > 12), 이어서 12:00에 2개(10 + 2 = 12)
            over = reserve(self.client, self.store, SLUG, 3, "2026-12-02", "12:00")
            counts_after_over = saved_counts()
            exact = reserve(self.client, self.store, SLUG, 2, "2026-12-02", "12:00")
        # Then: 3개는 「남은 수량 2개」로 거절(저장 그대로 1건), 2개는 예약 완료
        with self.subTest(quantity=3):
            self.assertEqual(over["message"], "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).",
                             f"11:00에 10개가 있을 때 12:00에 3개 → {over['message']!r} (남은 수량 2개 안내여야 한다)")
            self.assertEqual(counts_after_over["reservations"], 1)
        with self.subTest(quantity=2):
            self.assertTrue(exact["ok"], f"12:00에 2개 → {exact['message']!r} (예약 완료여야 한다)")
