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
