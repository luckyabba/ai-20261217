# 문제 3 리뷰 (review-diff · fixed-2 비교)

## 결론
필수 수정 없음. 범위 · 기능 보존 · 요청 완료 모두 통과.

## 확인한 결과
- 범위: `[범위] 통과 — fixed-2 뒤 수정 파일 1개 중 1개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로`. 바뀐 파일은 `reservations/views.py` 하나이고, 바뀐 줄은 51행(요일 비교 `weekday()`)과 66행(한도 합산 `pickup_at__date=pickup_date`) 두 곳이다. 안내 문구 · if/elif 순서 · 설정 숫자(제약 1 · 3)와 거절 · 저장 코드(제약 2)는 그대로다.
- 기능 보존: `[회귀 테스트] 7개 중 7개 통과`(OK · RP2 · RP3 · RP4 · RP5 · RP6 · PRIO), `[영향 범위] … 테스트가 없는 기능 0개`, `[그 밖의 테스트] test_3_ids.py 1개 중 1개 통과`.
- 요청 완료: `[재현 테스트] 2개 중 2개 통과`(C1 2건 중 2건 · C2 3건 중 3건). 측정의 규칙과 같은 경우 2/5 → 5/5.
- 서울 날짜: `pickup_at__date`는 `TIME_ZONE="Asia/Seoul"` · `USE_TZ=True`에서 서울 날짜로 걸린다. 생성된 SQL이 `django_datetime_cast_date(…, Asia/Seoul, UTC)`다. 08:00 경계를 따로 확인하는 테스트는 없다.
- 이 리뷰는 `check.py all`을 돌리지 않았다. 수정 쪽에서 돌린 결과: 문제 1 · 2 · 3 모두 회귀 · 재현 통과.

## 지적
| 구분 | 파일:줄 | 내용 |
|---|---|---|
| 필수 수정 | 없음 | 없음 |
| 참고 | `reservations/views.py:51` | 줄 끝에 요일 번호 기준 주석을 달았다. 동작은 같고 범위 위반은 아니다 |
| 참고 | `reservations/views.py:66` · `harness/CONTRACT-3.md` 영향 범위 표 | 「다른 날 예약은 한도에 세지 않는다」 · 「매장별 휴무 요일」은 새 기능이라 테스트가 없다. 측정에서는 통과했지만 테스트로 지켜지지 않는다. 이후 테스트 스킬로 보강을 권한다(이번 수정의 차단 사유 아님) |
| 참고 | 검사 출력 `[알림]` | after 측정이 `fixed-2-dirty`다. 커밋한 뒤 `check.py 3 --label after --base fixed-2`를 다시 돌리면 기록이 깔끔해진다 |

---

# 두 번째 리뷰 (code-review · fixed-2 ~ HEAD)

담당 서브에이전트가 diff를 읽고 낸 보고다. 테스트는 돌리지 않았다(통과 여부는 `check.py` 출력으로 따로 확인).

## 결론
Standards 필수 수정 0건 · 참고 1건 / Spec 필수 수정 0건 · 참고 0건. 필수 수정 없음.

## Standards
필수 수정: 없음 (수정 파일은 `reservations/views.py`만, 테스트 · harness 무변경)

참고(냄새 판단, 확정 위반 아님)
- possible Duplicated Code — `reservations/views.py:66`은 DB의 `pickup_at__date`(서울 날짜)로, `reservations/status.py:25`는 `timezone.localtime(pickup_at).date()`로 같은 「서울 날짜」를 자른다. `TIME_ZONE="Asia/Seoul"` · `USE_TZ=True`(`bakery/settings.py:59·61`)라 결과는 같다. 시간대 설정을 바꾸면 둘을 함께 봐야 한다. `status.py`는 수정 금지 파일이라 이번에 건드리지 않는 것이 맞다.

## Spec
필수 수정: 없음
- RP1: `weekday()`가 월=0 … 일=6으로 규칙과 같아 E2(월요일 휴무) · E3(일요일 허용)이 규칙대로다.
- RP6: `pickup_at__date=pickup_date`로 시각이 달라도 같은 날이면 더한다. E8(10+3>12 거절, 남은 2개) · E9(10+2=12 허용)가 규칙대로다. 08:00 서울 예약도 서울 날짜로 걸린다(코드 · 설정으로 확인).
- 제약 1(우선순위 순서) · 제약 2(저장 · 알림) · 제약 3(문구 · 숫자) 그대로. 영향 범위 표와 변경이 일치한다.

참고: 없음
