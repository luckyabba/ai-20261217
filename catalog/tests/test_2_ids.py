"""문제 2 ID 검사 — 상품 목록(CATALOG) · 회원가(PRICING) · 공통(COMMON) 기능의 ID가 매핑과 맞는지 본다.

검사 로직은 catalog/tests/ids.py. 규칙은 CLAUDE.md 「고유 ID」. 화면 동작을 확인하는 테스트가 아니다.
"""

from django.test import SimpleTestCase

from catalog.tests.ids import check_ids

DOMAINS = {"CATALOG", "PRICING", "COMMON"}


class FeatureIdTest(SimpleTestCase):
    def test_ids_match_feature_map(self):
        problems = check_ids(DOMAINS)
        self.assertEqual(problems, [], "ID 문제 " + str(len(problems)) + "건:\n" + "\n".join(problems))
