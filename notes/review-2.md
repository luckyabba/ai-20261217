# 문제 2 리뷰 (review-diff · baseline-2 비교)

## 결론
필수 수정 없음. 범위 · 기능 보존 · 요청 완료 모두 통과.

## 확인한 결과
- 범위: `[범위] 통과 — baseline-2 뒤 수정 파일 4개 중 4개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로`. 바뀐 앱 파일은 `catalog/shop_views.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html` · `catalog/templatetags/member.py`. `member.py`는 처음 「수정 파일」에 없었고, 사람이 승인해 `harness/CONTRACT-2.md` · `notes/analysis-2.md`(「문제 기록」 절)에 추가했다.
- 제약: 제약 1(설정 참조 `member.py:15` 한 곳) · 제약 2(`0.9` · `10%` · Decimal 반올림 제거) · 제약 3(설정값 그대로) · 제약 4(표시 형식 그대로) 모두 지켰다. 장바구니 float 곱셈은 정수 계산으로 바뀌었다. 테스트 값에 맞춘 분기 · 상수 없음.
- 기능 보존: `[회귀 테스트] 4개 중 4개 통과`(P1 · P2 · P3 · P4), `[영향 범위] … 테스트가 없는 기능 0개`, `[그 밖의 테스트] test_2_ids.py 1개 중 1개 통과`.
- 요청 완료: C1 통과(장바구니 단가 3,910원 = 상세 3,910원), G1 통과(설정 반영 화면 5/5), G2 통과(설정 참조 1곳 · 하드코딩 0곳). 15%로 바꿀 곳 4곳 → 1곳.
- 미확인: 이 리뷰는 `check.py all`을 돌리지 않았다. 픽업 예약 화면의 배너는 템플릿 상속으로 읽은 것(추측).

## 지적
| 구분 | 파일:줄 | 내용 |
|---|---|---|
| 필수 수정 | 없음 | 없음 |
| 참고 | `catalog/shop_views.py` 장바구니 · 주문의 `if tier == "gold"` | basic 할인율이 0이라 분기 없이도 같은 값이지만, 그대로 둬도 된다. 설정에 등급을 더할 때 함께 볼 것 |
| 참고 | `catalog/templatetags/member.py:15` · `catalog/context_processors.py:12` | 알 수 없는 등급이면 `KeyError`. `set_tier`가 `TIERS`로 걸러 지금은 문제 없음 |
| 참고 | `harness/CONTRACT-2.md` 「수정 파일」 | 네 번째 파일 추가의 근거가 대화의 선택 답과 분석 문서 한 줄뿐이다. 커밋 전에 두 문서의 변경을 한 번 읽어 볼 것 |

---

# 두 번째 리뷰 (code-review · baseline-2 ~ fixed-2)

담당 서브에이전트가 diff만 읽고 낸 보고다. 테스트는 돌리지 않았다(G1 · G2 통과 여부는 이 리뷰에서 확인하지 못함).

## 결론
Standards 필수 수정 0건 · 참고 4건 / Spec 필수 수정 0건 · 참고 2건. 필수 수정 없음.

## Standards
필수 수정: 없음 (CLAUDE.md 「공통 규칙」 · 「폴더」 표 위반 없음. 수정은 승인된 4개 파일 안, 테스트 · harness · seed 무변경, 값에 맞춘 분기 · 상수 없음)

참고(냄새 판단, 확정 위반 아님)
1. possible Repeated Switches / Duplicated Code — `catalog/shop_views.py:63-67`과 `:85-89`에 같은 `if tier == "gold": calc_member_price(...) else: product.price` 분기가 두 번 있다. 이 분기는 필요하다. `member_price()`가 일반 등급(할인율 0)에도 10원 미만을 버려 2,995원이 2,990원이 되기 때문이다(P1). 「등급별 단가」 함수 하나로 모을 수는 있다.
2. possible Mysterious Name — `shop_views.py:7`의 `member_price as calc_member_price`. 상세의 context 키 `member_price`와 이름이 겹치지 않게 한 별칭으로 보인다(추측).
3. possible Feature Envy / Middle Man 경계 — 뷰와 context processor가 템플릿 필터 모듈 `templatetags/member.py`의 일반 함수를 import한다. 사람이 승인한 구조이고 CLAUDE.md에 막는 규칙이 없어 문제로 보지 않는다.
4. possible Primitive Obsession — 등급이 문자열 `"gold"`/`"basic"`으로 흩어져 있다. 이번 변경 전부터 있던 구조다.

## Spec
필수 수정: 없음 (P2 · P4 · 제약 1~4 충족, `settings.MEMBER_DISCOUNT_RATES` 참조 `member.py` 한 곳, 뷰의 `0.9` · `10%` · `Decimal` 제거)

참고
1. 범위 밖 변경은 없다. `member.py` 추가는 승인된 범위이고, 상세 통일은 「다섯 화면이 따라간다」와 G2에 필요하다.
2. `member_price` 필터 docstring이 「목록에」에서 「화면에」로 바뀌었다. 동작에는 영향이 없다.
