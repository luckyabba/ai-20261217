"""문제 3 픽업 예약 — 회귀 테스트(지킬 기능: 고치기 전후 모두 통과).

맞다고 볼 값은 업무 규칙(docs/rules-3.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않는다.
테스트 이름의 첫 토막(test_rp2_…)이 검증 기준(harness/CONTRACT-3.md)의 번호다.
공통 조건: 본점 08:00~20:00 · 월요일 휴무 · 호두 깜빠뉴 하루 한도 12개 · 지금 = 2026-12-01(화) 14:00 서울 시각.
픽업 날짜는 화~토요일로 잡는다(월 · 일은 재현 테스트 C1이 맡는다).
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"
RP2_MSG = "픽업 시각은 08:00~19:30 사이여야 합니다."
RP3_MSG = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
RP4_MSG = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
RP5_MSG = "한 번에 1~10개까지 예약할 수 있습니다."
NOTHING_SAVED = {"reservations": 0, "notifications": 0}


class PickupFeatureTest(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category("빵", "bread", 1), price=4500, slug=SLUG)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_accepts_and_saves_reservation_and_notification(self):
        # Given: 수요일 11:00, 2개 (규칙을 모두 지킨 입력)
        with frozen_now(NOW):
            # When: 예약하기
            result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", "11:00")
        # Then: 예약 완료 문구 · 예약 1건 · 알림 1건
        self.assertTrue(result["ok"], f"수요일 11:00, 2개 → {result['message']!r} (「예약 완료」여야 한다)")
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_hours_until_30min_before_close(self):
        # Given: 정답 데이터셋 한 줄 = 한 행 (시각, 예약 완료 여부). 날짜는 수요일 12-02
        rows = [("19:30", True), ("19:31", False), ("08:00", True), ("07:59", False)]
        saved = 0
        for pickup_time, accepted in rows:
            with self.subTest(pickup_time=pickup_time):
                with frozen_now(NOW):
                    # When: 그 시각으로 2개 예약
                    result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", pickup_time)
                # Then: 받는 시각은 예약 완료, 넘은 시각은 안내 문구 · 저장 없음
                if accepted:
                    saved += 1
                    self.assertTrue(result["ok"], f"{pickup_time} → {result['message']!r} (예약 완료여야 한다)")
                else:
                    self.assertEqual(result["message"], RP2_MSG, f"{pickup_time} → 영업시간 안내여야 한다")
                self.assertEqual(saved_counts()["reservations"], saved)

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_pickup_from_two_hours_later(self):
        # Given: 지금 14:00(화), 같은 날 12-01 픽업 — 정확히 2시간 뒤(16:00)와 1분 모자란 15:59
        rows = [("16:00", True), ("15:59", False)]
        saved = 0
        for pickup_time, accepted in rows:
            with self.subTest(pickup_time=pickup_time):
                with frozen_now(NOW):
                    # When: 그 시각으로 2개 예약
                    result = reserve(self.client, self.store, SLUG, 2, "2026-12-01", pickup_time)
                # Then: 16:00은 예약 완료, 15:59는 2시간 안내 · 저장 없음
                if accepted:
                    saved += 1
                    self.assertTrue(result["ok"], f"지금 14:00일 때 {pickup_time} → {result['message']!r} (예약 완료여야 한다)")
                else:
                    self.assertEqual(result["message"], RP3_MSG, f"지금 14:00일 때 {pickup_time} → 2시간 안내여야 한다")
                self.assertEqual(saved_counts()["reservations"], saved)

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_pickup_date_within_seven_days(self):
        # Given: 오늘 12-01 기준 7일째(12-08 화)와 8일째(12-09 수)
        rows = [("2026-12-08", True), ("2026-12-09", False)]
        saved = 0
        for pickup_date, accepted in rows:
            with self.subTest(pickup_date=pickup_date):
                with frozen_now(NOW):
                    # When: 그 날짜 11:00에 2개 예약
                    result = reserve(self.client, self.store, SLUG, 2, pickup_date, "11:00")
                # Then: 7일째는 예약 완료, 8일째는 7일 안내 · 저장 없음
                if accepted:
                    saved += 1
                    self.assertTrue(result["ok"], f"{pickup_date} → {result['message']!r} (예약 완료여야 한다)")
                else:
                    self.assertEqual(result["message"], RP4_MSG, f"{pickup_date} → 7일 안내여야 한다")
                self.assertEqual(saved_counts()["reservations"], saved)

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_one_to_ten(self):
        # Given: 수량 1 · 10(받는다), 0 · 11(거절). 날짜는 12-02 · 12-03(수 · 목)로 나눠 한도에 걸리지 않게 한다
        rows = [(1, "2026-12-02", True), (10, "2026-12-03", True), (0, "2026-12-02", False), (11, "2026-12-02", False)]
        saved = 0
        for quantity, pickup_date, accepted in rows:
            with self.subTest(quantity=quantity):
                with frozen_now(NOW):
                    # When: 그 수량으로 11:00 예약
                    result = reserve(self.client, self.store, SLUG, quantity, pickup_date, "11:00")
                # Then: 1 · 10개는 예약 완료, 0 · 11개는 수량 안내 · 저장 없음
                if accepted:
                    saved += 1
                    self.assertTrue(result["ok"], f"{quantity}개 → {result['message']!r} (예약 완료여야 한다)")
                else:
                    self.assertEqual(result["message"], RP5_MSG, f"{quantity}개 → 수량 안내여야 한다")
                self.assertEqual(saved_counts()["reservations"], saved)

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_over_daily_limit_shows_remaining(self):
        with frozen_now(NOW):
            # Given: 한도 12개, 12-02 11:00에 이미 10개 예약
            first = reserve(self.client, self.store, SLUG, 10, "2026-12-02", "11:00")
            self.assertTrue(first["ok"], f"준비: 10개 예약 → {first['message']!r}")
            # When: 같은 시각에 3개(10 + 3 > 12), 이어서 2개(10 + 2 = 12)
            over = reserve(self.client, self.store, SLUG, 3, "2026-12-02", "11:00")
            counts_after_over = saved_counts()
            exact = reserve(self.client, self.store, SLUG, 2, "2026-12-02", "11:00")
        # Then: 3개는 「남은 수량 2개」로 거절(저장 그대로 1건), 2개는 예약 완료
        with self.subTest(quantity=3):
            self.assertEqual(over["message"], "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).")
            self.assertEqual(counts_after_over["reservations"], 1)
        with self.subTest(quantity=2):
            self.assertTrue(exact["ok"], f"한도를 딱 채우는 2개 → {exact['message']!r} (예약 완료여야 한다)")
            self.assertEqual(saved_counts()["reservations"], 2)

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_highest_priority_message_only(self):
        # Given: 규칙을 함께 어기는 입력 — (수량, 날짜, 시각, 보여야 할 안내). 순서: 수량 → 날짜 범위 → 영업시간 → 2시간
        rows = [
            (11, "2026-12-09", "07:59", RP5_MSG),  # 수량 11개 + 8일째 + 07:59 → 수량 안내 하나만
            (2, "2026-12-09", "07:59", RP4_MSG),  # 8일째 + 07:59 → 날짜 안내
            (2, "2026-12-01", "07:59", RP2_MSG),  # 오늘 07:59(영업시간 밖 + 2시간 안) → 영업시간 안내
        ]
        for quantity, pickup_date, pickup_time, expected in rows:
            with self.subTest(quantity=quantity, pickup_date=pickup_date, pickup_time=pickup_time):
                with frozen_now(NOW):
                    # When: 그 입력으로 예약
                    result = reserve(self.client, self.store, SLUG, quantity, pickup_date, pickup_time)
                # Then: 안내는 하나만(우선순위 가장 높은 문구) · 저장 없음
                self.assertEqual(result["message"], expected)
                self.assertEqual(saved_counts(), NOTHING_SAVED)
