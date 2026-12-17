# 문제 2 원인 분석 — 골드 회원 금액이 화면마다 다르다

코드는 고치지 않았다. 근거는 `docs/request-2.md` · `docs/rules-2.md` · `notes/problems.md` · `harness/CONTRACT-2.md` 「문제 기록」 · 직접 열어 본 코드다. 코드를 읽고 계산한 값을 `harness/results/2/measure-repro.json`의 잰 값과 맞춰 본 것이며, 앱을 따로 실행해 확인하지는 않았다.

## 1. 요청이 지나가는 길

| 화면 | 주소 → 뷰 → 템플릿 | 금액 계산 | 설정 읽나 |
|---|---|---|---|
| 목록 | `catalog/urls.py` → `catalog/views.py:49` product_list → `templates/catalog/product_list.html:22` | `catalog/templatetags/member.py:16-18` (필터 `member_price`: 정가 × (100−율) // 100 후 10원 미만 버림) | O (`member.py:16`) |
| 상세 | `catalog/urls.py:10` → `catalog/shop_views.py:14` product_detail → `product_detail.html:9` | `shop_views.py:17-19` (같은 식) | O (`shop_views.py:17`) |
| 장바구니 | `urls.py:12` → `shop_views.py:59` cart_view → `cart.html:13,15` | `shop_views.py:68-70`: `int(Decimal(price * 0.9).quantize(Decimal("1E1"), ROUND_HALF_UP))` | X (0.9 하드코딩) |
| 주문 | `urls.py:15-16` → `shop_views.py:78` order_create → `shop_views.py:96` 저장(`models.py:118-119`) → `order_complete.html:12,14` | `shop_views.py:91-92`: `int(price * 0.9) // 10 * 10` | X (0.9 하드코딩) |
| 배너 | `base.html:57` include → `templates/partials/header_extra.html:11` | 글자 「골드 회원 10% 할인」이 템플릿에 박혀 있음 | X |

## 2. 원인 — 계산으로 두 금액 설명 (4,350원 · 골드 · 2개)

| 화면 | 계산 | 결과 |
|---|---|---|
| 규칙 P2 (정답) | 4,350 × 90 ÷ 100 = 3,915 → 10원 미만 버림 | 3,910원 (2개 = 7,820원) |
| 상세 | 4,350 × 90 // 100 = 3,915; 3,915 − 3,915 % 10 | 3,910원 |
| 목록 | 상세와 같은 식 | 3,910원 |
| 장바구니 | `4350 * 0.9` = 3915.0 → `Decimal(3915.0).quantize(1E1, ROUND_HALF_UP)`: 일의 자리 5는 올림 → 3,920 (줄 금액 3,920 × 2 = 7,840) | 3,920원 / 7,840원 |
| 주문 | `int(3915.0) // 10 * 10` = 3,910 (버림) | 3,910원 / 7,820원 |

- 원인 ①: 같은 값 3,915를 장바구니는 반올림(3,920), 나머지는 버림(3,910)으로 처리한다. 상세 3,910원과 장바구니 3,920원이 모두 이 계산으로 나온다.
- 일의 자리가 5로 끝나는 값에서만 어긋난다(추측: 5,000원 → 4,500원처럼 끝자리가 0이면 같아 보인다. 계산만 했고 실행해 확인하지 않았다).
- 원인 ②(별개): 장바구니 · 주문 · 배너가 `MEMBER_DISCOUNT_RATES`를 읽지 않아 설정을 바꿔도 따라가지 않는다. 측정에서 15% 덮어쓰기 시 목록 O · 상세 O · 장바구니 X · 주문 X · 배너 X (5곳 중 2곳).

## 3. 할인율을 15%로 바꾸려면

- 코드 3곳: `catalog/shop_views.py:70` · `catalog/shop_views.py:92` · `templates/partials/header_extra.html:11`
- 설정 1곳: `bakery/settings.py:69` (운영팀이 바꾼다 — 제약 3)
- 합계 4곳(측정의 「15%로 바꿀 곳: 4」와 같다). 계산식 자체는 4군데에 복사돼 있고(`shop_views.py:17-19` · `member.py:16-18` · `:68-70` · `:91-92`), 그중 둘만 설정을 읽는다.

## 4. 방법 비교

| | A (추천) | B |
|---|---|---|
| 내용 | 장바구니 · 주문 뷰가 `member.py`의 `member_price()`를 불러 쓰고, 배너 율은 `context_processors.member`가 설정에서 읽어 넘긴 값을 `{{ }}`로 쓴다 | 새 `catalog/pricing.py`에 공용 함수를 만들고 필터 · 상세 · 장바구니 · 주문 모두 그것을 쓴다 |
| 바꾸는 파일 | 3개 (`shop_views.py` · `context_processors.py` · `header_extra.html`) | 5개 (새 파일 + `member.py` 포함) |
| 화면 값 변화 | 장바구니 3,920 → 3,910원 · 7,840 → 7,820원만 | 같음 |
| 영향 | 목록 필터는 불러 쓰기만 | 이미 맞는 필터 · 상세까지 바꿈 |

조심할 점(추측, 실행해 보지 않음): 장바구니의 float 곱셈은 정수 계산으로 바뀌어야 한다. 15%에서 4,350 × 85 // 100 = 3,697 → 3,690원이 규칙 문서와 같은 식이다.

## 5. 수정 파일 · 건드리지 않을 파일 · 영향 화면

- 수정 파일: `catalog/shop_views.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html` · `catalog/templatetags/member.py`
  - (수정 단계 보완) G2가 설정 참조 1곳을 요구한다. 배너 율을 넘기는 `context_processors.py`가 설정을 직접 읽으면 2곳이 되므로, `member.py`에 `member_rate(tier)`를 두어 설정을 읽는 유일한 곳으로 하고 `member_price()` · 배너가 이 함수를 쓴다. 사람이 승인함.
- 건드리지 않을 파일: `bakery/settings.py`(운영팀) · 목록 · 상세 · 장바구니 · 주문 완료 템플릿 · `base.html` · `models.py` · `urls.py` · `views.py` · seed · `bakery/diagnostics.py` · `reservations/` 전체 · 테스트 · `harness/` · `docs/`
- 함께 영향받는 화면: `context_processors.member`는 `bakery/settings.py:43`에서 모든 템플릿에 값을 넘기고, `header_extra.html`은 `base.html:57`이 모든 화면에 넣는다. 그래서 배너는 홈 · 목록 · 상세 · 장바구니 · 주문 완료와, 문제 3 쪽 화면인 픽업 예약 입력(`templates/reservations/new.html`) · 예약 완료(`done.html`)에도 보인다(템플릿 상속으로 읽은 것, 화면은 열어 보지 않음 — 추측).

## 6. 지킬 기능 체크리스트(`notes/keep-2.md`)에 없는 영향 기능

- 장바구니 줄 금액 · 합계(P3), 주문 줄 금액 · 주문 합계(P3)
- 헤더 배너의 할인율(P4) — 예약 화면에도 보인다
- 일반 등급 정가 표시(P1): 장바구니 · 주문 · 상세
- 상품 목록 골드 회원가 칸(P2) — 불러 쓰기만 하지만 같은 함수라 회귀를 지켜야 한다
- 헤더 등급 선택 폼(`header_extra.html:3-10`) — 「지킬 기능」 표에 없는 새 기능
