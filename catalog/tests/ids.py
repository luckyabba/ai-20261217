"""ID 검사 테스트의 공통 로직 — notes/FEATURE_MAP.md와 테스트 파일 주석의 ID를 맞춰 본다.

검사하는 것(규칙은 CLAUDE.md 「고유 ID」):
  1. 형식: 기능 ID `F-{DOMAIN}-{NNN}` · 테스트 ID `T-{DOMAIN}-{NNN}-{TYPE}-{NNN}`
  2. 중복: 기능 ID · 테스트 ID가 저장소 안에서 한 번씩만 나온다
  3. 어긋남: 매핑의 테스트 이름이 실제 테스트 함수로 있고, 테스트 위 주석의 ID가 매핑과 같다
테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 건너뛴다.
테스트 위 주석에 ID가 없는 테스트(베이스라인으로 고정된 문제 1 테스트)는 주석 검사에서 건너뛴다.
이 파일은 검사 로직만 담고 테스트 케이스를 정의하지 않는다(테스트는 test_2_ids.py · test_3_ids.py).
"""

import re
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[2]
MAP_PATH = APP_DIR / "notes" / "FEATURE_MAP.md"
TEST_DIRS = [APP_DIR / "catalog" / "tests", APP_DIR / "reservations" / "tests"]

DOMAINS = {"CATALOG", "PRICING", "PICKUP", "COMMON"}
TYPES = {"FUNC", "REG", "INT", "PERF"}

FEATURE_RE = re.compile(r"^F-(?P<domain>[A-Z]+)-(?P<num>\d{3})$")
TEST_RE = re.compile(r"^T-(?P<domain>[A-Z]+)-(?P<num>\d{3})-(?P<type>[A-Z]+)-(?P<seq>\d{3})$")
TEST_ENTRY_RE = re.compile(r"^(?P<tid>\S+)\s*→\s*(?P<name>\S+)$")
COMMENT_RE = re.compile(r"^\s*#\s*기능:.*·\s*(?P<fid>F-[A-Z]+-\d{3})\s*·\s*(?P<tid>T-[A-Z]+-\d{3}-[A-Z]+-\d{3})\s*$")
DEF_RE = re.compile(r"^\s*def\s+(?P<name>test_\w+)\s*\(")


def read_mapping(path=MAP_PATH):
    """매핑 표의 기능 행을 읽는다. 반환: [{fid, feature, code, tests: [(tid, name)], raw_tests, criteria}]"""
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.startswith("| F-"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 5:
            raise ValueError(f"매핑 행의 칸이 5개가 아니다: {line}")
        fid, feature, code, raw_tests, criteria = cells
        tests = []
        for entry in [e.strip() for e in raw_tests.split("·") if e.strip() and e.strip() != "—"]:
            found = TEST_ENTRY_RE.match(entry)
            tests.append((found.group("tid"), found.group("name")) if found else (entry, None))
        rows.append({"fid": fid, "feature": feature, "code": code,
                     "tests": tests, "raw_tests": raw_tests, "criteria": criteria})
    return rows


def read_test_files(dirs=None):
    """테스트 파일의 함수와 주석 ID를 읽는다.
    반환: (함수 이름 집합, [{file, line, name, fid, tid}]) — 주석 ID가 있는 테스트만 목록에 든다."""
    names, tagged = set(), []
    for directory in dirs or TEST_DIRS:
        for path in sorted(Path(directory).glob("test_*.py")):
            lines = path.read_text(encoding="utf-8").splitlines()
            for i, line in enumerate(lines):
                found = DEF_RE.match(line)
                if not found:
                    continue
                names.add(found.group("name"))
                # 바로 위의 주석 줄들에서 ID 주석을 찾는다
                j = i - 1
                while j >= 0 and lines[j].lstrip().startswith("#"):
                    tag = COMMENT_RE.match(lines[j])
                    if tag:
                        tagged.append({"file": path.name, "line": j + 1, "name": found.group("name"),
                                       "fid": tag.group("fid"), "tid": tag.group("tid")})
                        break
                    j -= 1
    return names, tagged


def check_ids(domains=None, map_path=MAP_PATH, test_dirs=None):
    """문제 목록(빈 목록이면 통과)을 돌려준다. domains가 있으면 그 업무 영역의 행만 본다."""
    problems = []
    rows = read_mapping(map_path)
    names, tagged = read_test_files(test_dirs)

    # 2. 중복 — 저장소 전체 기준
    seen_f, seen_t = {}, {}
    for row in rows:
        if row["fid"] in seen_f:
            problems.append(f"기능 ID 중복: {row['fid']}")
        seen_f[row["fid"]] = row
        for tid, _ in row["tests"]:
            if tid in seen_t:
                problems.append(f"테스트 ID 중복: {tid}")
            seen_t[tid] = row

    # 1 · 3. 형식과 어긋남 — 맡은 업무 영역의 행만
    for row in rows:
        fmatch = FEATURE_RE.match(row["fid"])
        if not fmatch:
            problems.append(f"기능 ID 형식 오류: {row['fid']}")
            continue
        if fmatch.group("domain") not in DOMAINS:
            problems.append(f"{row['fid']}: 업무 영역이 {sorted(DOMAINS)}에 없다")
        if domains is not None and fmatch.group("domain") not in domains:
            continue
        for tid, name in row["tests"]:
            tmatch = TEST_RE.match(tid)
            if not tmatch or name is None:
                problems.append(f"{row['fid']}: 테스트 칸 형식 오류(`테스트 ID → 이름`이어야 한다): {tid}")
                continue
            if tmatch.group("type") not in TYPES:
                problems.append(f"{tid}: 종류가 {sorted(TYPES)}에 없다")
            if tmatch.group("domain") != fmatch.group("domain") or tmatch.group("num") != fmatch.group("num"):
                problems.append(f"{tid}: 기능 ID({row['fid']})의 영역 · 번호와 다르다")
            if name not in names:
                problems.append(f"{tid} → {name}: 그 이름의 테스트 함수가 없다")

    # 3. 테스트 위 주석 ↔ 매핑
    for tag in tagged:
        fmatch = FEATURE_RE.match(tag["fid"])
        if domains is not None and fmatch and fmatch.group("domain") not in domains:
            continue
        where = f"{tag['file']}:{tag['line']} {tag['name']}"
        row = seen_f.get(tag["fid"])
        if row is None:
            problems.append(f"{where}: 주석의 기능 ID {tag['fid']}가 매핑에 없다")
            continue
        if (tag["tid"], tag["name"]) not in row["tests"]:
            problems.append(f"{where}: 주석의 {tag['tid']}가 매핑 {tag['fid']} 행의 테스트 칸에 이 이름으로 없다")
    return problems
