#!/usr/bin/env python3
"""광주소프트웨어마이스터고 2학년 4반 급식/시간표 조회 (NEIS 교육정보 개방 포털).

사용법:
  python3 tools/school.py meal [날짜]        급식 (조식/중식/석식)
  python3 tools/school.py timetable [날짜]   2학년 4반 시간표
  python3 tools/school.py all [날짜]         급식 + 시간표

날짜: today(기본), tomorrow, yesterday, 또는 YYYYMMDD / YYYY-MM-DD
NEIS_API_KEY가 ~/.openclaw/.env 나 환경변수에 있으면 사용한다.
키가 없으면 NEIS가 최대 5줄만 돌려줘서 시간표 6교시 이후가 잘린다.
"""
import datetime
import json
import os
import re
import sys
import urllib.parse
import urllib.request

OFFICE_CODE = "F10"
SCHOOL_CODE = "7140392"
GRADE = "2"
CLASS_NM = "4"
BASE = "https://open.neis.go.kr/hub"
KST = datetime.timezone(datetime.timedelta(hours=9))
WEEKDAYS = "월화수목금토일"


def api_key():
    if os.environ.get("NEIS_API_KEY"):
        return os.environ["NEIS_API_KEY"]
    # 김비서 실행 환경에서는 ~/.openclaw/.env 를 못 읽을 수 있어서 스크립트 옆 파일을 먼저 본다
    key_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".neis_key")
    try:
        with open(key_path) as f:
            key = f.read().strip()
            if key:
                return key
    except OSError:
        pass
    env_path = os.path.expanduser("~/.openclaw/.env")
    try:
        with open(env_path) as f:
            for line in f:
                if line.startswith("NEIS_API_KEY="):
                    return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return None


def parse_date(arg):
    today = datetime.datetime.now(KST).date()
    if arg in (None, "", "today", "오늘"):
        return today
    if arg in ("tomorrow", "내일"):
        return today + datetime.timedelta(days=1)
    if arg in ("yesterday", "어제"):
        return today - datetime.timedelta(days=1)
    return datetime.datetime.strptime(arg.replace("-", ""), "%Y%m%d").date()


def fetch(service, params):
    query = {
        "Type": "json",
        "pIndex": "1",
        "pSize": "100",
        "ATPT_OFCDC_SC_CODE": OFFICE_CODE,
        "SD_SCHUL_CODE": SCHOOL_CODE,
        **params,
    }
    key = api_key()
    if key:
        query["KEY"] = key
    url = f"{BASE}/{service}?{urllib.parse.urlencode(query)}"
    with urllib.request.urlopen(url, timeout=15) as resp:
        data = json.load(resp)
    if service not in data:
        return []
    return data[service][1]["row"]


def meal(day):
    rows = fetch("mealServiceDietInfo", {"MLSV_YMD": day.strftime("%Y%m%d")})
    if not rows:
        return "급식 정보 없음 (주말, 방학 또는 미등록)"
    lines = []
    for r in rows:
        # 알레르기 번호 "(1.5.6)" 와 공백 정리
        dishes = re.sub(r"\s*\([0-9.]+\)", "", r["DDISH_NM"])
        dishes = ", ".join(d.strip() for d in dishes.split("<br/>") if d.strip())
        lines.append(f"[{r['MMEAL_SC_NM']}] {dishes}")
    return "\n".join(lines)


# 주말·공휴일·휴업일이면 시간표 대신 이 한 줄만 출력한다. 아침 브리핑은 이 줄을 보면
# 시간표 부분을 통째로 뺀다 (2026-11-07: 토요일에 '1~4교시 토요휴업일'이 나와서).
NO_CLASS = "수업 없는 날"
NO_CLASS_WORDS = ("휴업일", "공휴일", "방학")


def timetable(day):
    if day.weekday() >= 5:
        return NO_CLASS
    rows = fetch("hisTimetable", {
        "ALL_TI_YMD": day.strftime("%Y%m%d"),
        "GRADE": GRADE,
        "CLASS_NM": CLASS_NM,
    })
    if not rows or all(any(w in r["ITRT_CNTNT"] for w in NO_CLASS_WORDS) for r in rows):
        return NO_CLASS
    rows.sort(key=lambda r: int(r["PERIO"]))
    lines = [f"{r['PERIO']}교시 {r['ITRT_CNTNT']}" for r in rows]
    if not api_key() and len(rows) >= 5:
        lines.append("(NEIS 키가 없어 5교시까지만 표시될 수 있음)")
    return "\n".join(lines)


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("meal", "timetable", "all"):
        print(__doc__)
        sys.exit(1)
    day = parse_date(sys.argv[2] if len(sys.argv) > 2 else None)
    header = f"{day.strftime('%Y-%m-%d')} ({WEEKDAYS[day.weekday()]})"
    parts = [header]
    if sys.argv[1] in ("meal", "all"):
        parts.append("■ 급식\n" + meal(day))
    if sys.argv[1] in ("timetable", "all"):
        parts.append(f"■ {GRADE}학년 {CLASS_NM}반 시간표\n" + timetable(day))
    print("\n\n".join(parts))


if __name__ == "__main__":
    main()
