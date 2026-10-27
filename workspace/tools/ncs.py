#!/usr/bin/env python3
"""오늘 풀 NCS 영역(수리능력 / 의사소통)을 알려준다.

규칙 (영재 요청, 2026-10-25): 주(월~일) 단위로 두 패턴을 매주 번갈아 반복.
  A주: 월·수·금·일 = 수리능력, 화·목·토 = 의사소통
  B주: 월·수·금·일 = 의사소통, 화·목·토 = 수리능력
2026-10-26(월) 주가 B주 (그 주 월요일 의사소통, 화요일 수리능력으로 풀었음).

사용법: python3 tools/ncs.py [YYYY-MM-DD]
"""
import datetime
import sys

KST = datetime.timezone(datetime.timedelta(hours=9))
B_WEEK_MONDAY = datetime.date(2026, 10, 26)
DAYS = "월화수목금토일"


def subject(day):
    monday = day - datetime.timedelta(days=day.weekday())
    is_b_week = ((monday - B_WEEK_MONDAY).days // 7) % 2 == 0
    mwfs = day.weekday() in (0, 2, 4, 6)  # 월·수·금·일
    if is_b_week:
        return ("의사소통" if mwfs else "수리능력"), "B주"
    return ("수리능력" if mwfs else "의사소통"), "A주"


def main():
    day = (datetime.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1
           else datetime.datetime.now(KST).date())
    subj, week = subject(day)
    print(f"오늘 NCS: {subj} ({day:%m/%d} {DAYS[day.weekday()]}요일, {week})")


if __name__ == "__main__":
    main()
