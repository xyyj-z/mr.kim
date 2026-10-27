#!/usr/bin/env python3
"""schedule.md에서 [D-day] 표시가 붙은 일정의 남은 날짜를 계산한다.

사용법: python3 tools/dday.py
"""
import datetime
import os
import re

KST = datetime.timezone(datetime.timedelta(hours=9))
SCHEDULE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "schedule.md")


def main():
    today = datetime.datetime.now(KST).date()
    lines = []
    with open(SCHEDULE) as f:
        for line in f:
            m = re.match(r"- (\d{4}-\d{2}-\d{2}) \(.\) (.*?)\s*\[D-day\]", line.strip())
            if not m:
                continue
            day = datetime.date.fromisoformat(m.group(1))
            left = (day - today).days
            if left < 0:
                continue
            label = "D-DAY" if left == 0 else f"D-{left}"
            lines.append(f"{m.group(2)} ({m.group(1)}): {label}")
    print("\n".join(lines) if lines else "D-day 일정 없음")


if __name__ == "__main__":
    main()
