#!/usr/bin/env python3
"""오늘 풀 코테 언어(Python / SQL)를 알려준다.

규칙 (영재 요청): NCS처럼 매일, 하루씩 번갈아 5문제.
2026-10-26(월) = Python, 10-27 = SQL, 10-28 = Python, 10-29 = SQL ... (주말 포함 매일 교대)
이 순서는 영재가 실제로 푼 기록(memory/2026-10-26~29.md)과 같다.
2026-11-10에 브리핑에 빠져 있던 걸 영재가 지적해서 스크립트로 고정했다.

사용법: python3 tools/coding.py [YYYY-MM-DD]
"""
import datetime
import sys

KST = datetime.timezone(datetime.timedelta(hours=9))
PYTHON_DAY = datetime.date(2026, 10, 26)
DAYS = "월화수목금토일"
COUNT = 5


def language(day):
    return "Python" if (day - PYTHON_DAY).days % 2 == 0 else "SQL"


def main():
    day = (datetime.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1
           else datetime.datetime.now(KST).date())
    print(f"오늘 코테: {language(day)} {COUNT}문제 ({day:%m/%d} {DAYS[day.weekday()]}요일)")


if __name__ == "__main__":
    main()
