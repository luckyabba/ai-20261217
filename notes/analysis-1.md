# 문제 1 원인 분석 — 상품 목록이 점점 느려진다

코드는 고치지 않았다. 근거는 `docs/request-1.md` · `docs/rules-1.md` · `notes/problems.md` · `harness/CONTRACT-1.md` 「문제 기록」 · 직접 열어 본 코드다. 실행해서 쿼리를 센 것이 아니라 **코드를 읽고 계산한 값을 잰 숫자와 맞춰 본 것**이다.

## 1. 요청이 지나가는 길

| 순서 | 파일:줄 | 하는 일 |
|---|---|---|
| 주소 | `catalog/urls.py:9` | `products/` → `views.product_list` |
| 뷰 | `catalog/views.py:29` | 판매 중 상품을 종류 순서 · 상품명 순으로 가져온다(R1 · R2). 쿼리 1번 |
| 뷰 | `catalog/views.py:33` | `?category=`가 있으면 종류를 찾는다. 쿼리 1번(종류를 고른 때만) |
| 뷰 | `catalog/views.py:37` · `:9-13` | 종류 필터 목록 `category_nav()`. 쿼리 1번 |
| 템플릿 | `templates/catalog/product_list.html:5` | `products\|length`로 상품 전체를 한 번 읽어 온다(결과를 보관해 아래 반복에서 다시 쓴다) |
| 템플릿 | `product_list.html:17-31` | 상품 한 줄마다 아래 속성을 읽는다 |
| 모델 | `catalog/models.py:51-72` | 속성마다 쿼리를 낸다 |
| 기타 | `catalog/context_processors.py:6-13` · `bakery/settings.py:31` | 회원 등급은 서명 쿠키 세션에서 읽는다. DB 쿼리 없음 |

상품 한 줄에서 나는 쿼리:

| 템플릿 줄 | 읽는 값 | 모델 줄 | 쿼리 수 |
|---|---|---|---|
| `product_list.html:20` | `product.category.name` | (외래키, 미리 가져오지 않음) | 1 |
| `product_list.html:23` | `product.ingredient_names` | `models.py:54` `ingredients.order_by("name")` | 1 |
| `product_list.html:24` | `product.stock_total` | `models.py:62` `stocks.filter(...).aggregate(...)` | 1 |
| `product_list.html:27` | `product.rating_summary` (`class` 조건) | `models.py:68` `reviews.filter(...).aggregate(...)` | 1 |
| `product_list.html:27` | `product.rating_summary` (화면 글자) | 같은 속성을 한 번 더 부르면 또 쿼리 | 1 |
| 합계 | | | **상품 1개당 5개** |

## 2. 왜 느린가 — 계산한 쿼리 수와 잰 숫자

고정 쿼리: 상품 목록 1 + 종류 필터 1 (+ `?category=`가 있으면 종류 찾기 1).

| 화면 | 상품 수 | 계산 | 잰 쿼리 수(`harness/results/1/measure-repro.json`) | 맞나 |
|---|---|---|---|---|
| 케이크 `?category=cake` | 20 | 20 × 5 + 3 = 103 | 103 | 맞다 |
| 식빵·하드빵 `?category=bread` | 120 | 120 × 5 + 3 = 603 | 603 | 맞다 |
| 전체 `/products/` | 600 | 600 × 5 + 2 = 3,002 | 3,002 | 맞다 |

세 화면이 모두 한 자리까지 맞고, 재현 표의 「고정 2~3개」 차이도 설명된다(종류를 고른 화면만 종류 찾기 쿼리가 하나 더 있다).

**원인**: 목록 표가 상품마다 종류 · 재료 · 재고 · 별점을 따로 DB에서 가져온다(상품 1개당 쿼리 5개). 상품이 늘면 쿼리 수가 정비례로 늘고 시간도 따라 늘어난다(전체 600개 → 3,002개 쿼리, 1,782ms).

## 3. 어떻게 고칠지 — 방법 두 가지

둘 다 화면 값 · 형식(R1~R7)은 그대로 두고, 제약 1(페이지를 나누지 않는다) · 제약 2(결과를 저장해 두지 않는다)를 지킨다. 쿼리는 상품 수와 무관하게 상수(약 5~6개)가 된다.

| | 방법 A: 모델 속성이 미리 가져온 값을 쓴다 | 방법 B: 뷰에서 미리 계산해 템플릿이 새 값을 읽는다 |
|---|---|---|
| 하는 일 | 뷰가 종류 · 재료 · 재고(매장 포함) · 리뷰를 한꺼번에 미리 가져온다. `Product`의 세 속성이 쿼리를 새로 내지 않고 미리 가져온 값으로 같은 식을 계산한다 | 뷰가 상품마다 재료 글자 · 재고 · 별점을 계산해 새 이름으로 붙이고, 템플릿이 그 이름을 읽는다 |
| 바꾸는 파일 | `catalog/views.py` · `catalog/models.py` (2개) | `catalog/views.py` · `templates/catalog/product_list.html` (2개) |
| 화면 값 | 그대로 | 그대로 |
| 규칙 계산 위치 | 모델 한 곳(상세 화면과 공유) | 뷰에 R3 · R4 · R5 계산이 한 벌 더 생긴다. 상세 화면의 `rating_summary`와 따로 놀 수 있다 |
| 템플릿 | 그대로(별점 속성을 두 번 읽어도 추가 쿼리 없음) | 바뀐다 |
| 영향 | 상품 상세의 별점 줄도 같은 속성을 쓴다 | 목록 화면에만 한정 |

**추천: 방법 A.** 파일 수는 같지만 규칙(R3 · R4 · R5)을 모델 한 곳에 두고, 템플릿을 건드리지 않아 화면 모양이 바뀔 여지가 없다. 대신 상세 화면(`product_detail.html:21`)이 같은 속성을 쓰므로 그 화면도 테스트로 지켜야 한다.

방법 A에서 조심할 점(코드에서 읽은 것, 아직 해 보지 않았다):
- 미리 가져온 값은 `.all()`로 읽어야 한다. 지금 속성들은 `.order_by(...)` · `.filter(...)` · `.aggregate(...)`로 쿼리를 새로 내서, 이것을 그대로 두고 미리 가져오기만 추가하면 쿼리가 줄지 않는다.
- 별점은 지금 DB가 합 · 개수를 세고 `ROUND_HALF_UP`으로 올린다(`models.py:71`). 파이썬으로 옮길 때도 이 반올림을 그대로 써야 한다(`round()`는 4.25 → 4.2라 규칙 R5와 다르다 — `docs/rules-1.md` 「용어 · 참고」).
- 재료 가나다순은 지금 DB 정렬이다(`models.py:54`). 파이썬에서 정렬하면 정렬 기준이 DB와 다를 수 있다(추측 — 확인하지 않았다). 미리 가져올 때 DB에서 `order_by("name")`로 정렬해 두는 쪽이 같은 순서를 보장한다.
- 속성을 미리 가져오지 않은 곳(상세 화면)에서도 값이 같아야 한다. 미리 가져온 값이 없으면 지금처럼 DB에서 읽는 길이 남아 있어야 한다.
- R7(재고 · 리뷰 변경이 다음 요청에 바로 보인다): 요청마다 새로 가져오므로 지켜진다. 요청을 넘어 값을 보관하면(캐시) 제약 2 위반이다.

## 4. 고치면 어디까지 영향이 가나

| 바꿀 코드 | 쓰는 곳 | 영향을 받는 기능 |
|---|---|---|
| `Product.ingredient_names` (`models.py:51`) | `product_list.html:23`만 (검색으로 확인) | 목록의 주요 재료 칸(R3) |
| `Product.stock_total` (`models.py:59`) | `product_list.html:24`만 | 목록의 재고 칸 · 「품절」(R4) |
| `Product.rating_summary` (`models.py:65`) | `product_list.html:27`(두 번) · `product_detail.html:21` | 목록의 별점 칸(R5) · **상품 상세의 리뷰 머리 별점(R5)** |
| `views.product_list` (`views.py:27`) | `catalog/urls.py:9`, 템플릿의 `catalog:product_list` 링크(`base.html:54` · `home.html:11,13` · `order_complete.html:20` · `product_detail.html:5`) | 판매 중 상품만(R1) · 종류 순서 · 가나다순(R2) · 종류 선택 화면 · 상품명 링크(R6) · 새로 고침 반영(R7) |

- **함께 영향받는 화면**: 상품 상세(`catalog/shop_views.py:14` → `product_detail.html:21`의 별점). 홈 · 장바구니 · 주문 화면은 이 속성들을 쓰지 않는다(검색 결과에 없음).
- **건드리지 않는 것**: `category_nav()`(홈과 목록이 함께 쓰므로 바꾸지 않는다), `product_list.html`, `shop_views.py`, `member.py` · `bakery_format.py`(쿼리를 내지 않음).
- `notes/keep-1.md`에는 예시 한 줄(재고 · 품절)만 있다. 아래 기능은 체크리스트에 아직 없다.

체크리스트에 없어서 더해야 할 기능:
1. 주요 재료는 가나다순 3개까지, 더 있으면 「외 N개」(R3)
2. 별점은 숨김 리뷰를 뺀 평균 · 리뷰 수, 없으면 「리뷰 없음」(R5) — 목록과 상품 상세 둘 다
3. 판매 중지 상품은 목록에 안 보인다(R1)
4. 종류 순서 · 가나다순(R2)
5. 상품명을 누르면 상세로 간다(R6)
6. 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다(R7)
7. 종류를 골라도(`?category=`) 같은 규칙으로 보인다

## 4-1. 바꿀 파일을 이 둘로 정한 근거 — 사용처 검색 결과

| 검색 | 결과 | 뜻 |
|---|---|---|
| `ingredient_names` · `stock_total` · `rating_summary` (`.py` · `.html` 전체) | `product_list.html:23` · `:24` · `:27`(두 번), `product_detail.html:21`. 파이썬에서 부르는 곳 없음 | 세 속성은 템플릿에서만 읽힌다. 계산을 바꿔도 목록과 상세의 별점 줄까지만 영향 |
| `Product` 사용 (`views.py` · `shop_views.py`) | `views.py:18`(홈 개수) · `:29`(목록) · `shop_views.py:15`(상세) · `:42`(담기) · `:62` · `:82`(`in_bulk`, 장바구니 · 주문) | 목록에 나올 상품을 만드는 곳은 `views.py:29` 한 곳 |
| `stocks` · `reviews` · `ingredients` (앱 코드) | `models.py:54,62,68`, `shop_views.py:24-26`, `product_detail.html:14,22`(나머지는 모델 정의 · seed · 테스트 도구) | 쿼리를 내는 줄은 `models.py`(목록용)와 `shop_views.py`(상세용 — 자기 쿼리를 따로 만든다) |
| `product_list` / `product_list.html` | `urls.py:9` 연결, `views.py:40`이 그리는 유일한 곳, 링크는 `base.html:54` · `home.html:11,13` · `order_complete.html:20` · `product_detail.html:5` | 링크는 주소를 가리킬 뿐이라 뷰 코드와 무관 |

판단:
- `catalog/models.py` — 쿼리 5개 중 4개를 내는 줄(`:54` · `:62` · `:68`)이 있다. 안 바꾸면 쿼리가 줄지 않는다.
- `catalog/views.py` — 목록 상품 쿼리(`:29`)가 있는 유일한 곳이라 종류 · 재료 · 재고 · 리뷰를 미리 가져오는 일을 여기서만 할 수 있다.
- 바꾸지 않는 파일 — `product_list.html`(속성 이름이 그대로라 불필요), `shop_views.py`(세 속성을 안 씀), `category_nav()`(쿼리 1개 고정, 홈과 함께 씀).
- 한 파일만 고치기 — `models.py`만 고쳐 `Product` 기본 쿼리에 넣으면 `shop_views.py:15,42,62,82`의 모든 조회가 바뀌어 범위가 넓다. `views.py`만 고치면 속성이 쿼리를 새로 내서 효과가 없다.

## 5. 읽지 못한 것 · 확인하지 않은 것

- 쿼리 수는 코드를 읽어 계산한 값이다. 서버 창 `[디버그]` 줄은 보지 않았다.
- `product_detail.html:5`의 `product.category` 접근 등 상세 화면의 쿼리 수는 이번 문제의 범위가 아니라 계산하지 않았다.
- SQLite 정렬 방식과 파이썬 정렬 차이는 추측이다.
