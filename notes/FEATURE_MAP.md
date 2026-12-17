# 기능–코드–테스트 매핑

파일을 고쳤을 때 그 영향 범위의 테스트만 먼저 골라 돌리기 위한 표다. 한 행 = 기능 하나. 규칙은 `CLAUDE.md` 「공통 규칙」의 선별 규칙 · 매핑 유지 규칙을 따른다.

- 기능 ID · 테스트 ID 형식은 `CLAUDE.md` 「고유 ID」를 따른다.
- 코드 칸: 그 기능을 구현한 `파일:함수`. 모든 화면이 실행하는 코드에는 「공용」을 붙인다.
- 테스트 칸: `테스트 ID → 테스트 이름`을 ` · `로 이어 쓴다. 아직 테스트가 없는 기능은 비워 둔다(ID 검사 테스트가 건너뛴다).
- 검증 기준 번호: `harness/CONTRACT-N.md`의 번호(R1 · G1 …). 검사 도구가 읽는 번호는 그대로다.
- 문제 1 · 2 · 3 기능을 모두 채웠다. 문제 2 · 3의 테스트 칸은 3단계에서 두 담당이 보고한 것을 메인 대화가 한 번에 적었다.
- 문제 1 테스트는 베이스라인 커밋(`baseline-1`)으로 고정돼 있어 테스트 위 주석에 ID가 없다. 매핑이 ID를 대신 잇는다.

## 기능 매핑

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | catalog/views.py:product_list | T-CATALOG-001-FUNC-001 → test_r1_inactive_hidden · T-CATALOG-001-FUNC-002 → test_r1_category_filter_active_only | R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | catalog/views.py:product_list | T-CATALOG-002-FUNC-001 → test_r2_category_then_name | R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | catalog/models.py:Product.ingredient_names · templates/catalog/product_list.html:23 | T-CATALOG-003-FUNC-001 → test_r3_rule_example_five · T-CATALOG-003-FUNC-002 → test_r3_limit_boundary | R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | catalog/models.py:Product.stock_total · templates/catalog/product_list.html:24 | T-CATALOG-004-FUNC-001 → test_r4_open_stores_only · T-CATALOG-004-FUNC-002 → test_r4_sold_out_boundary | R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | catalog/models.py:Product.rating_summary · templates/catalog/product_list.html:27 · templates/catalog/product_detail.html:21 | T-CATALOG-005-FUNC-001 → test_r5_rounding · T-CATALOG-005-FUNC-002 → test_r5_no_visible_review · T-CATALOG-005-FUNC-003 → test_r5_detail_rating_head | R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | templates/catalog/product_list.html:17 · catalog/urls.py | T-CATALOG-006-FUNC-001 → test_r6_link_to_detail | R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | catalog/views.py:product_list · catalog/models.py:Product.stock_total · catalog/models.py:Product.rating_summary | T-CATALOG-007-FUNC-001 → test_r7_stock_change_shows_next_request · T-CATALOG-007-FUNC-002 → test_r7_review_change_shows_next_request | R7 |
| F-CATALOG-008 | 목록을 여는 쿼리 수가 상품 수와 무관하다 (재현) | catalog/views.py:product_list · catalog/models.py:Product.ingredient_names · catalog/models.py:Product.stock_total · catalog/models.py:Product.rating_summary | T-CATALOG-008-REG-001 → test_g1_query_count_independent_of_product_count | G1 |
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | catalog/shop_views.py:product_detail · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · catalog/context_processors.py:member · catalog/templatetags/member.py:member_price | T-PRICING-001-FUNC-001 → test_p1_basic_sees_list_price | P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | catalog/templatetags/member.py:member_rate · catalog/templatetags/member.py:member_price · catalog/shop_views.py:product_detail · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create | T-PRICING-002-FUNC-001 → test_p2_gold_price_floors_to_10won | P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create | T-PRICING-003-FUNC-001 → test_p3_line_and_order_total · T-PRICING-003-FUNC-002 → test_p3_cart_line_and_total | P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | 공용 templates/partials/header_extra.html:11 · 공용 catalog/context_processors.py:member · catalog/templatetags/member.py:member_rate | T-PRICING-004-FUNC-001 → test_p4_banner_rate_matches_applied_rate | P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 (재현) | catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · catalog/shop_views.py:product_detail | T-PRICING-005-REG-001 → test_c1_cart_unit_equals_detail_price | C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (재현) | catalog/shop_views.py · catalog/templatetags/member.py:member_rate · catalog/templatetags/member.py · 공용 catalog/context_processors.py · 공용 templates/partials/header_extra.html | T-PRICING-006-REG-001 → test_g1_rate_setting_reaches_all_screens | G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고 화면 코드에 숫자를 적지 않는다 (재현) | catalog/*.py · templates/**/*.html | T-PRICING-007-REG-001 → test_g2_rate_read_once_no_hardcoding | G2 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고 예약 1건과 매장 알림 1건을 저장한다 | reservations/views.py:reservation_new | T-PICKUP-001-FUNC-001 → test_ok_accepts_and_saves_reservation_and_notification | OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | reservations/views.py:reservation_new | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_within_hours_until_30min_before_close | RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | reservations/views.py:reservation_new | T-PICKUP-003-FUNC-001 → test_rp3_pickup_from_two_hours_later | RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | reservations/views.py:reservation_new | T-PICKUP-004-FUNC-001 → test_rp4_pickup_date_within_seven_days | RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | reservations/views.py:reservation_new | T-PICKUP-005-FUNC-001 → test_rp5_quantity_one_to_ten | RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | reservations/views.py:reservation_new | T-PICKUP-006-FUNC-001 → test_rp6_over_daily_limit_shows_remaining | RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | reservations/views.py:reservation_new | T-PICKUP-007-FUNC-001 → test_prio_highest_priority_message_only | PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고 휴무가 아닌 요일에는 받는다 (재현) | reservations/views.py:reservation_new | T-PICKUP-008-REG-001 → test_c1_closed_weekday_rejected_other_weekday_accepted | C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 (재현) | reservations/views.py:reservation_new | T-PICKUP-009-REG-001 → test_c2_daily_limit_counts_all_times_of_the_day | C2 |

## 공용 코드 — 바뀌면 테스트 전체를 돌린다

모든 화면(또는 모든 요청)이 실행하는 코드다. 이 파일이 바뀌면 영향 범위를 좁히지 않고 전부 돌린다.

| 코드(파일) | 왜 공용인가 |
|---|---|
| templates/base.html | 모든 화면의 뼈대. 메뉴 · 헤더 배너를 그린다(`base.html:55,57`) |
| templates/partials/header_extra.html | 헤더 배너 · 등급 선택. `base.html:57`이 모든 화면에 넣는다 |
| templates/partials/nav_extra.html | 모든 화면의 메뉴(`base.html:55`) |
| catalog/context_processors.py:member | 모든 템플릿에 회원 등급 · 할인율을 넘긴다(`bakery/settings.py:43`) |
| bakery/settings.py · bakery/urls.py | 모든 요청의 설정 · 주소 |
