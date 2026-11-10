#!/usr/bin/env python3
"""밤 22:10 자습실 알림 (2026-11-10에 22:20에서 바꿈). 영재는 월~목에만 기숙사를 쓴다 (2026-11-01 요청).

금~일, 그리고 NEIS 학사일정에 '공휴일'·'휴업일'로 잡힌 날은 NO_REPLY를 출력해서
아무것도 보내지 않는다. NEIS 조회가 실패하면 알림을 놓치지 않도록 그냥 보낸다.

사용법: python3 tools/dorm_reminder.py [YYYY-MM-DD]
"""
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import school  # noqa: E402

MESSAGE = "<@1160584449222774914> 자습실 갈 시간이에요! 얼른 자습실로 이동하세요. 🎩"
DORM_DAYS = (0, 1, 2, 3)  # 월·화·수·목
OFF_KINDS = ("공휴일", "휴업일")


def day_off(day):
    """그날이 공휴일/휴업일이면 행사 이름, 아니면 None."""
    rows = school.fetch("SchoolSchedule", {"AA_YMD": day.strftime("%Y%m%d")})
    for r in rows:
        if r.get("SBTR_DD_SC_NM") in OFF_KINDS:
            return r["EVENT_NM"]
    return None


def main():
    day = (datetime.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1
           else datetime.datetime.now(school.KST).date())
    if day.weekday() not in DORM_DAYS:
        print("NO_REPLY")
        return
    try:
        off = day_off(day)
    except Exception:
        off = None
    print("NO_REPLY" if off else MESSAGE)


if __name__ == "__main__":
    main()
