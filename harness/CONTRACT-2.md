# 문제 2 회원가 검증 기준 — 지킬 기능과 재현 테스트

- 검증 기준 = 고치기 전후에 바뀌면 안 되는 기능(회귀 테스트)과, 1단계(문제 재현)에서 본 문제를 재현하는 조건(재현 테스트)의 목록이다. 회귀 테스트가 「지킬 기능」 표를, 재현 테스트가 「재현 테스트」 표를 검사한다.
- 개선 요청서: `docs/request-2.md` · 업무 규칙: `docs/rules-2.md`(P1~P4 · 제약 사항)
- 테스트가 「맞다」고 볼 금액은 **업무 규칙으로 계산한 값**이다. 지금 화면에 나오는 금액을 베끼지 않는다(베끼면 버그까지 정답이 된다).
- 표의 번호(R4 · C1 …)는 「기능 한 줄 → 테스트(`test_r4_…`) → 검사 출력에서 그 기능의 한 줄」을 잇는 고리다. 사람은 기능 이름으로 읽는다.

| 이 문서의 절 | 채우는 때 | 채우는 사람 |
|---|---|---|
| 문제 기록 · 재현 | 1단계 문제 재현 | Claude(재서 채우고 내가 승인) |
| 문제 기록 · 원인 분석 추천안, 영향 범위 표의 앞 세 칸 | 2단계 원인 · 범위 | Claude(내가 읽고 판단) |
| 지킬 기능 · 재현 테스트 표의 비어 있는 칸, 영향 범위 표의 마지막 칸, 비교표 | 3단계 기능 중심 테스트 | Claude(내가 쓰기 확인 창에서 확인) |

## 문제 기록

### 재현 — 1단계에 Claude가 재서 채운다(쓰기 확인 창에서 내가 보고 승인한다)

보낼 말: 교안 「1단계 문제 재현」 장의 측정 프롬프트를 내가 Claude 창에 보낸다. 측정 조건: 골드 등급, 호두 깜빠뉴(정가 4,350원) 2개.

| 화면 | 보인 금액·문구 |
|---|---|
| 목록(식빵·하드빵)의 골드 회원가 | 3,910원 |
| 상세 회원가 | 3,910원 |
| 장바구니 단가 / 합계 | 3,920원 / 7,840원 |
| 주문 완료 금액 | 7,820원 |
| 헤더 배너 문구 | 「골드 회원 10% 할인」 |

- 업무 규칙으로 계산한 회원가와 다른 화면: 규칙(P2) 회원가는 4,350 × 90 ÷ 100 = 3,915 → 3,910원, 2개 합계(P3)는 3,910 × 2 = 7,820원이다. 목록(3,910원) · 상세(3,910원) · 주문 완료(7,820원) · 배너(10%)는 규칙과 같고, **장바구니만 다르다**(단가 3,920원 · 합계 7,840원).
- 설정 반영 확인(할인율을 15%로 덮어써 본 결과, 측정 출력): 다섯 화면 중 2곳만 따라간다 — 목록 O, 상세 O, 장바구니 X(3,920원), 주문 X(3,910원), 헤더 배너 X(골드 회원 10% 할인). 설정 참조 2곳, 하드코딩 3곳(`catalog/shop_views.py:70` · `catalog/shop_views.py:92` · `templates/partials/header_extra.html:11`).
- 측정 명령: `harness\measure.py 2 --label repro` → `harness/results/2/measure-repro.json`. 원인은 이 단계에서 정하지 않는다(2단계). 측정은 커밋하지 않은 `CLAUDE.md` 변경이 있는 상태에서 했다(측정 출력의 알림).

### 원인 분석 추천안 — 2단계(원인 · 범위)에 분석이 끝나면 Claude가 채운다(내가 쓰기 확인 창에서 읽고 판단한다)

「함께 영향받는 화면」 = 바꿀 코드를 함께 쓰는 다른 화면이다(예: 문제 1에서는 상품 상세의 별점 · 홈의 종류 메뉴).

- 원인: 골드 금액을 계산하는 코드가 화면마다 따로 있다(상세 `catalog/shop_views.py:17-19` · 목록 필터 `catalog/templatetags/member.py:16-18` · 장바구니 `catalog/shop_views.py:68-70` · 주문 `catalog/shop_views.py:91-92`). 앞 둘만 설정 `MEMBER_DISCOUNT_RATES`를 읽는다. 장바구니는 `product.price * 0.9`를 10원 단위로 **반올림**(`ROUND_HALF_UP`)하므로 4,350 × 0.9 = 3915.0 → 3,920원(합계 7,840원), 주문은 `int(3915.0) // 10 * 10`으로 **버림**이라 3,910원(합계 7,820원)이고, 상세는 4,350 × 90 // 100 = 3,915 → 3,915 − 5 = 3,910원이다. 배너는 템플릿에 「골드 회원 10% 할인」 글자가 박혀 있다(`templates/partials/header_extra.html:11`). 그래서 금액이 어긋나고(장바구니만 반올림), 할인율 설정을 바꿔도 장바구니 · 주문 · 배너 3곳이 따라가지 않는다. 15%로 바꾸려면 코드 3곳(`catalog/shop_views.py:70` · `catalog/shop_views.py:92` · `templates/partials/header_extra.html:11`)과 설정 1곳(`bakery/settings.py:69`, 운영팀)이 필요하다.
- 추천 방법과 이유: 방법 A(추천) — 이미 설정을 읽고 10원 미만 버림을 하는 `catalog/templatetags/member.py`의 `member_price()` 한 함수를 장바구니 · 주문 뷰가 불러 쓰고(필요하면 상세도), 배너의 할인율은 `catalog/context_processors.py`가 설정에서 읽어 넘긴 값(예: `member_discount_rate`)을 `{{ }}`로 쓴다. 파일 3개(+상세까지 통일하면 같은 `shop_views.py`), 새 파일 없음, 목록 · 상세 · 주문 · 배너 화면 값은 10%에서 그대로다(바뀌는 것은 장바구니 단가 3,920 → 3,910원, 합계 7,840 → 7,820원뿐 — 규칙 P2 · P3). 방법 B — 새 `catalog/pricing.py`에 공용 함수를 만들고 필터 · 상세 · 장바구니 · 주문이 모두 그것을 부른다: 계산 위치가 한 곳이 되지만 파일이 5개로 늘고(새 파일 포함) 이미 맞게 동작하는 목록 필터 · 상세 코드까지 건드려 영향이 넓다. 제약 1 · 2(설정 한 곳 · 화면 코드에 숫자와 버림 규칙을 적지 않음)는 두 방법 모두 지킨다. 조심할 점: 장바구니는 float(`* 0.9`)을 쓰므로 정수 계산(`price * (100 - rate) // 100`)으로 바뀌어야 한다. 15%에서 4,350 × 85 // 100 = 3,697 → 3,690원이 되는지는 실행해 보지 않았다(추측 — 식은 규칙 문서와 같다). 배너 문구의 「골드」 글자도 등급 이름이라 템플릿에 남아도 되는지는 사람이 판단한다.
- 수정 파일(이 파일만 수정 스킬이 고친다 — 경로만): catalog/shop_views.py · catalog/context_processors.py · templates/partials/header_extra.html
- 건드리지 않을 파일: bakery/settings.py(할인율 설정값은 운영팀이 바꾼다 — 제약 3) · catalog/templatetags/member.py(방법 A에서는 불러 쓰기만 한다) · catalog/templatetags/bakery_format.py(금액 표시 형식) · templates/catalog/product_list.html · templates/catalog/product_detail.html · templates/catalog/cart.html · templates/catalog/order_complete.html · templates/base.html · catalog/models.py · catalog/urls.py · catalog/views.py · catalog/seeding.py · bakery/diagnostics.py · reservations/ 전체(문제 3) · catalog/tests/ · reservations/tests/ · harness/ · docs/
- 함께 영향받는 화면: `catalog/context_processors.py` 는 모든 화면 템플릿에 값을 넘기고(`bakery/settings.py:43`), `templates/partials/header_extra.html`은 `templates/base.html:57`이 모든 화면에 넣는다 — 그래서 헤더 배너는 홈(`templates/catalog/home.html`) · 상품 목록 · 상품 상세 · 장바구니 · 주문 완료 · 픽업 예약 입력(`templates/reservations/new.html`) · 픽업 예약 완료(`templates/reservations/done.html`, 문제 3 쪽 화면)에 함께 보인다. 골드 회원이 예약 화면에서 보는 배너 문구가 바뀔 수 있다(10%에서는 그대로). 장바구니 · 주문 뷰(`catalog/shop_views.py`)는 `cart_view`(`/cart/`)와 `order_create`(`/order/`) → 주문 완료(`order_complete`가 저장된 단가 · 줄 금액을 보여 줌) 화면이 이어서 받는다.
- 영향 요약(한 문장 — 기능마다의 근거는 아래 「영향 범위」 표): 파일 3개를 바꾸면 골드 회원의 장바구니 단가 · 줄 금액 · 합계, 주문 단가 · 합계(주문 완료 화면), 그리고 홈 · 목록 · 상세 · 장바구니 · 주문 완료 · 픽업 예약 화면 머리글의 할인 배너 문구가 영향을 받는다.
- 자세한 분석: `notes/analysis-2.md`

## 지킬 기능 (회귀 테스트: 고치기 전후 모두 통과)

데이터 · 금액 칸은 3단계(기능 중심 테스트)에 테스트 스킬이 채운다. 금액은 업무 규칙으로 계산한 값과 그 식이다.

| 번호 | 지킬 기능 (사람이 읽는 이름) | 확인할 화면과 입력 | 규칙으로 계산한 금액·문구 (식) |
|---|---|---|---|
| P1 | 일반 등급에는 모든 화면에서 정가가 보인다 | 상품 4,350원(`basic-4350`) · 2,995원(`basic-2995`). 일반 4,350원 × 2개 → 목록 · 상세 · 장바구니 · 주문 화면. 같은 상품 골드 → 목록 · 상세 · 주문 단가(장바구니 단가는 C1이 맡는다). 일반 2,995원 × 3개 → 장바구니 · 주문 화면 | 일반 4,350원: 정가 그대로 4,350원, 배너 없음 / 골드 4,350원: 4,350 × 90 ÷ 100 = 3,915 → 3,910원 / 일반 2,995원 × 3: 단가 2,995원, 줄 금액 2,995 × 3 = 8,985원, 주문 금액 8,985원, 배너 없음 |
| P2 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | 상품 4,350원 · 5,000원, 골드 1개 → 목록 · 상세 · 주문 단가(5,000원은 장바구니 단가도), 할인율 10% | 4,350 × 90 ÷ 100 = 3,915 → 10원 미만 버림 → 3,910원 / 5,000 × 90 ÷ 100 = 4,500 → 4,500원 |
| P3 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | 골드 주문: ① 4,350원 상품(회원가 3,910원) 2개 ② 그 2개 + 5,000원 상품(회원가 4,500원) 1개 → 주문 완료 화면. 보강: 골드 5,000원 상품 2개 → 장바구니 줄 금액 · 합계 · 주문 금액 | ① 3,910 × 2 = 7,820원 ② 7,820 + 4,500 = 12,320원 / 보강: 4,500 × 2 = 9,000원(합계 = 줄 금액 하나 = 9,000원) |
| P4 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | 할인율 10%(`override_settings`)인 골드 등급 → 상품 상세 · 홈 · 상품 목록 · 장바구니의 배너 | 「골드 회원 10% 할인」(배너 율 = 적용 율 10) |

## 재현 테스트 (1단계의 문제를 재현: 고치기 전에는 실패가 정상, 고친 뒤 통과)

| 번호 | 문제 (한 줄) | 확인할 화면과 입력 | 통과 조건 |
|---|---|---|---|
| C1 | 장바구니 단가도 상세 화면의 회원가와 같다 | 골드 등급, 호두 깜빠뉴(정가 4,350원) 2개 → 상세 · 장바구니 · 주문 화면(규칙: 단가 3,910원, 합계 7,820원) | 골드, 호두 깜빠뉴 2개: 장바구니 단가 = 상세 회원가, 장바구니 합계 = 주문 금액 |
| G1 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | 골드 등급, 호두 깜빠뉴 2개, 할인율 15%로 덮어쓰고 목록 · 상세 · 장바구니 · 주문 · 헤더 배너 (규칙: 4,350 × 85 ÷ 100 = 3,697.5 → 3,690원, 배너 「골드 회원 15% 할인」) | 테스트 안에서만 할인율을 15%로 덮어쓰고(`override_settings`) `follow_report()`로 다섯 곳 모두 따름(5/5) |
| G2 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | 앱 코드(`catalog/`의 `.py` · `templates/`의 `.html`)를 `source_report()`로 훑는다 | `source_report()`: 설정 참조 1곳, 하드코딩 0곳 |

- C1은 지금 틀린 **알려진 버그**다. 지금 화면의 장바구니 단가를 정답으로 옮겨 적지 않는다.
- 설정 참조 = 앱 코드가 할인율 설정 `MEMBER_DISCOUNT_RATES`에 접근하는 곳이다. 하드코딩 = 앱 코드(`catalog/`의 `.py`, `templates/`의 `.html`)에 할인 숫자나 문구(`0.9`, `10%` 등)를 직접 적은 곳이다.

## 영향 범위 — 바꿀 코드가 영향을 주는 기능과 그 기능을 지키는 테스트

이번 수정이 어디까지 영향을 주는지를 **기능의 말로** 적는 표다. 왼쪽에서 오른쪽으로 읽는다: 무엇을 바꾸나 → 어느 기능이 영향을 받나 → 근거 → 그 기능을 어느 테스트가 지키나.

- 2단계(원인 · 범위): 원인 분석이 앞의 세 칸을 채운다. 바꿀 함수 · 템플릿마다 그것을 쓰는 곳을 검색해, 영향을 받는 기능을 화면의 말로 적는다. 「지킬 기능」 표에 있는 기능이면 번호를 괄호에 적고, 없으면 「새 기능」이라고 적는다.
- 3단계(기능 중심 테스트): 테스트 스킬이 마지막 칸을 채운다. 영향을 받는 기능마다 그 코드를 실행하는 테스트 번호를 적고, 테스트가 없는 기능은 이유를 적는다.
- 영향을 받는 기능이 내 체크리스트(`notes/keep-2.md`)에 없으면 ★ 줄로 더한다. 검사 출력은 이 표의 기능에 ★를 붙이고, 테스트가 없는 기능을 `[영향 범위]` 줄로 알린다.

| 바꿀 코드 (파일:함수) | 영향을 받는 기능 (어느 화면의 무엇) | 근거 (쓰는 곳 파일:줄) | 실행하는 테스트 |
|---|---|---|---|
| catalog/shop_views.py:cart_view (68-73) | 장바구니에서 골드 회원의 단가 · 줄 금액 · 합계 (P2 · P3, 재현 C1) | `templates/catalog/cart.html:13` · `:15`(`line.unit_price` · `line.line_total`), 뷰가 `shop_views.py:74`에서 합계 계산, 주소 `catalog/urls.py:12` | P2 (test_p2_gold_price_floors_to_10won) · P3 (test_p3_cart_line_and_total) · C1 (test_c1_cart_unit_equals_detail_price) · G1 (test_g1_rate_setting_reaches_all_screens) · G2 (test_g2_rate_read_once_no_hardcoding) |
| catalog/shop_views.py:cart_view (72) | 장바구니에서 일반 등급은 정가 단가로 보이는 부분 (P1) | `catalog/shop_views.py:72` · `templates/catalog/cart.html:13` | P1 (test_p1_basic_sees_list_price) |
| catalog/shop_views.py:order_create (91-97) | 주문 완료 화면에서 골드 회원의 단가 · 줄 금액과 주문 합계 (P2 · P3, 재현 C1) | `templates/catalog/order_complete.html:12` · `:14`, 저장 `catalog/models.py:118-119`, `catalog/shop_views.py:96-99`, 주소 `catalog/urls.py:15-16` | P2 (test_p2_gold_price_floors_to_10won) · P3 (test_p3_line_and_order_total) · C1 (test_c1_cart_unit_equals_detail_price) · G1 (test_g1_rate_setting_reaches_all_screens) · G2 (test_g2_rate_read_once_no_hardcoding) |
| catalog/shop_views.py:order_create (93-94) | 주문 완료 화면에서 일반 등급은 정가로 저장 · 표시되는 부분 (P1) | `catalog/shop_views.py:94` · `templates/catalog/order_complete.html:12` | P1 (test_p1_basic_sees_list_price) |
| catalog/shop_views.py:product_detail (17-19, 방법 A에서 통일할 때만) | 상품 상세에서 골드 회원가를 보여 주는 부분 (P2) | `templates/catalog/product_detail.html:9`, 주소 `catalog/urls.py:10` | P2 (test_p2_gold_price_floors_to_10won) · G2 (test_g2_rate_read_once_no_hardcoding) |
| catalog/shop_views.py:product_detail (23) | 상품 상세에서 일반 등급은 정가만 보이는 부분 (P1) | `templates/catalog/product_detail.html:8-9` | P1 (test_p1_basic_sees_list_price) |
| catalog/templatetags/member.py:member_price (불러 쓰기만 하고 고치지 않음, 방법 A) | 상품 목록에서 골드 회원가 칸 (P2) | `templates/catalog/product_list.html:22`(`member_price` 필터), 화면 `catalog/views.py:49` | P2 (test_p2_gold_price_floors_to_10won) |
| catalog/context_processors.py:member (신규 값 추가) | 모든 화면 머리글의 골드 할인 배너 문구 — 홈 · 목록 · 상세 · 장바구니 · 주문 완료 · 픽업 예약 입력 · 픽업 예약 완료 (P4) | `bakery/settings.py:43`(모든 템플릿에 적용), `templates/base.html:57` → `templates/partials/header_extra.html:11`, 예약 화면 `templates/reservations/new.html:1` · `done.html:1`(`base.html` 상속) | P4 (test_p4_banner_rate_matches_applied_rate) · G1 (test_g1_rate_setting_reaches_all_screens). 픽업 예약 입력 · 완료 화면의 배너는 문제 3 쪽 화면이라 이 테스트들이 열지 않는다 |
| catalog/context_processors.py:member (11) | 상품 목록 · 상세에서 등급별로 회원가 칸을 보일지 정하는 부분 (P1 · P2) | `catalog/context_processors.py:11` → `templates/catalog/product_list.html:14` · `:22` · `templates/catalog/product_detail.html:9` | P1 (test_p1_basic_sees_list_price) · P2 (test_p2_gold_price_floors_to_10won) |
| templates/partials/header_extra.html:11 | 헤더 배너 「골드 회원 10% 할인」 문구 (P4) | `templates/base.html:57`, 배너를 읽는 곳 `catalog/tests/pricing_flow.py:55` | P4 (test_p4_banner_rate_matches_applied_rate) · G1 (test_g1_rate_setting_reaches_all_screens) · G2 (test_g2_rate_read_once_no_hardcoding) |
| templates/partials/header_extra.html:3-10 | 헤더에서 회원 등급을 고르는 폼 (새 기능) | `templates/base.html:57` · `catalog/shop_views.py:32-37`(set_tier) | 새 기능 — 테스트 없음: 등급 선택 폼 화면 자체(글자 · 선택 칸)를 확인하는 테스트는 만들지 않았다. 폼이 보내는 등급 변경은 제공 도구 `set_tier`로 모든 테스트가 지나간다 |

## 비교표 — 규칙으로 계산한 값과 지금 코드가 낸 값 (3단계에 테스트를 돌린 뒤 Claude가 채운다)

회귀는 같아야 하고(지금 코드도 규칙을 지킨다), 재현은 지금 달라야 한다(4단계 수정에서 고칠 이번 문제다). 회귀인데 다르면 Claude가 멈추고 묻는다.

| 번호 | 규칙으로 계산한 값 | 지금 코드가 낸 값 | 같나 | 뜻 |
|---|---|---|---|---|
| P1 | 일반 4,350원 → 4,350원 · 골드 → 3,910원 · 일반 2,995원 × 3 → 단가 2,995원 · 줄 금액 8,985원 · 배너 없음 | 같은 값이 나왔다(`[회귀 테스트]` 통과) | 같다 | 일반 등급 정가 표시는 지금도 규칙대로다 |
| P2 | 4,350원 → 3,910원 · 5,000원 → 4,500원 | 같은 값이 나왔다(목록 · 상세 · 주문 단가, 5,000원은 장바구니 단가도) | 같다 | 목록 · 상세 · 주문은 규칙대로다. 4,350원의 장바구니 단가만 다르다(C1) |
| P3 | 3,910원 × 2 = 7,820원 · 7,820 + 4,500 = 12,320원 · (보강) 4,500 × 2 = 9,000원 | 같은 값이 나왔다 | 같다 | 줄 금액 · 합계 계산은 규칙대로다(주문 금액은 7,820원 · 12,320원) |
| P4 | 「골드 회원 10% 할인」(상세 · 홈 · 목록 · 장바구니) | 같은 문구가 나왔다 | 같다 | 지금 설정 10%에서 배너는 맞다. 설정을 바꿔도 따라가는지는 G1이 맡는다 |
| C1 | 장바구니 단가 3,910원(= 상세 회원가), 합계 7,820원(= 주문 금액) | 단가 3,920원 · 상세 3,910원, 합계 7,840원 · 주문 7,820원 | 다르다 | 알려진 버그: 장바구니만 3,915를 반올림한다. 4단계에서 고친다 |
| G1 | 15%에서 다섯 화면 모두 3,690원 · 「골드 회원 15% 할인」(5/5) | 설정 반영 화면 2/5 — 목록 O · 상세 O · 장바구니 X(3,920원) · 주문 X(3,910원) · 헤더 배너 X(골드 회원 10% 할인) | 다르다 | 알려진 버그: 장바구니 · 주문 · 배너가 설정을 읽지 않는다. 4단계에서 고친다 |
| G2 | 설정 참조 1곳 · 하드코딩 0곳 | 설정 참조 2곳(`catalog/shop_views.py:17` · `catalog/templatetags/member.py:16`) · 하드코딩 3곳(`shop_views.py:70` · `:92` · `header_extra.html:11`) | 다르다 | 알려진 버그: 계산식이 여러 곳에 복사돼 있다. 설정 참조가 1곳이 되려면 상세(`shop_views.py:17`)도 `member_price()`를 불러 써야 한다 |

## 테스트 작성 규칙

- 테스트 파일: `catalog/tests/test_2_features.py`(회귀) · `catalog/tests/test_2_problem.py`(재현). 테스트 이름은 이 문서의 번호로 시작한다(`test_p2_…` · `test_c1_…` · `test_g1_…`).
- 제공 도구(고치지 않는다):
  - `catalog/tests/pricing_flow.py`: `screen_prices(client, slug, quantity, tier)` — 등급 선택 → 목록 → 상세 → 장바구니 → 주문을 따라 하고, 다섯 곳에 보이는 금액과 문구를 읽는다
  - `harness/problems/p2_member_price.py`: `follow_report(seen)`(할인율 15%일 때 다섯 곳이 따르는가), `source_report()`(설정 참조와 하드코딩 위치)
  - `catalog/tests/factories.py`: `make_category` · `make_product`

## 하지 말 것

- 베이스라인 커밋(`baseline-2` 태그) 뒤 테스트 · 검증 기준(「문제 기록」 절은 빼고) · 검증 도구 · seed 수정
