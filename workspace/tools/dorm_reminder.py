#!/usr/bin/env python3
"""밤 22:10 자습실 알림 (2026-11-10에 22:20에서 바꿈). 영재는 월~목에만 기숙사를 쓴다 (2026-11-01 요청).

금~일, 그리고 NEIS 학사일정에 '공휴일'·'휴업일'로 잡힌 날은 아무것도 보내지 않는다.
NEIS 조회가 실패하면 알림을 놓치지 않도록 그냥 보낸다.

2026-11-18부터는 메시지를 직접 한 번만 보낸다 (tools/discord_once.py). 그날 22:00 이후 이미
올라가 있으면 안 보내고, 항상 NO_REPLY를 출력한다. 11/18에 네트워크가 끊겼다 붙으면서
OpenClaw가 같은 알림을 3번 보낸 일이 있어서 바꿨다. 끝내 못 보내면 종료 코드 1로 끝나서
delivery-guard가 다시 실행한다 (다시 실행돼도 이미 올라간 걸 확인하니 중복되지 않는다).

2026-12-29부터는 22:00~22:59에만 보낸다. 노트북이 자다 깨면 밀린 알림이 엉뚱한 시각에 실행되는데,
22시 전에는 '22:00 이후에 올라갔나' 확인이 항상 실패해서 저녁 6시에 4번까지 갔다.

사용법: python3 tools/dorm_reminder.py [YYYY-MM-DD] [--dry]

"""
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import school  # noqa: E402
import delivery  # noqa: E402
import discord_once  # noqa: E402

# 멘션은 OpenClaw가 맨 앞에 자동으로 붙인다 (직접 쓰면 @영재가 두 번 나옴, 2026-11-19).
MESSAGE = "자습실 갈 시간이에요! 얼른 자습실로 이동하세요. 🎩"
SEND_FROM = datetime.time(22, 0)
SEND_UNTIL = datetime.time(23, 0)  # 이 시각부터는 안 보낸다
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
    if "--dry" not in sys.argv:
        delivery.clear_failed("bcdbc59d-8c65-4d71-82a1-0c4116f4dd19")  # 실패 표시는 이번 실행이 실패할 때만 다시 생긴다
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry" in sys.argv
    day = (datetime.date.fromisoformat(args[0]) if args
           else datetime.datetime.now(school.KST).date())
    if day.weekday() not in DORM_DAYS:
        print("NO_REPLY" if not dry else "보내지 않음 (금~일)")
        return
    since = datetime.datetime.combine(day, SEND_FROM, tzinfo=school.KST)
    until = datetime.datetime.combine(day, SEND_UNTIL, tzinfo=school.KST)
    if not dry and not since <= datetime.datetime.now(school.KST) < until:
        print("NO_REPLY")  # 밀린 알림이 엉뚱한 시각에 실행됨
        return
    try:
        off = day_off(day)
    except Exception:
        off = None
    if off:
        print("NO_REPLY" if not dry else f"보내지 않음 ({off})")
        return
    if dry:
        print(f"보냄: {MESSAGE}")
        return
    ok = discord_once.send_once(discord_once.ASSISTANT, MESSAGE, since, until=until)
    print("NO_REPLY")
    if not ok:
        delivery.mark_failed("bcdbc59d-8c65-4d71-82a1-0c4116f4dd19")  # exit 1 대신: 오류 원문이 디스코드에 안 가게
        return


if __name__ == "__main__":
    main()
