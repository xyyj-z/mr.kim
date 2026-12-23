#!/usr/bin/env python3
"""영재가 'todo-log 올려줘'를 깜빡하고 자도, 새벽 4시에 전날 todo-log를 자동으로 올린다 (2026-11-19 요청).

- 날짜: 4시 이후에 실행되면 '어제' (자정 넘어서도 공부하니까 하루의 끝을 새벽 4시로 본다).
  맥북이 자고 있어서 늦게 실행돼도 (예: 아침 8시에 깨면 그때) 어제 날짜로 올린다.
- 내용: memory/YYYY-MM-DD.md 의 [x] → ✅, [ ] → ❌. 틀은 AGENTS.md의 todo-log 틀과 똑같다.
  순공 시간은 영재가 말해 준 적이 없으니 ⏱️ 줄은 뺀다 (메모 파일에 '순공'이 적혀 있으면 넣는다).
- 이미 그 날짜 todo-log가 todo-log💻 채널에 올라가 있으면 아무것도 안 한다 (영재가 직접 올린 날).
- 그 날 할 일 파일이 없거나 비어 있으면 아무것도 안 한다.
- 디스코드에는 한 번만 보낸다 (tools/discord_once.py). 못 보내면 종료 코드 1 → delivery-guard가 다시 실행.
항상 NO_REPLY를 출력한다.

사용법: python3 tools/todo_autolog.py [YYYY-MM-DD] [--dry]   (--dry: 올릴 내용만 출력)
"""
import datetime
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import delivery  # noqa: E402
import discord_once  # noqa: E402

KST = datetime.timezone(datetime.timedelta(hours=9))
WORKSPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODO_LOG = "channel:1483621998512050327"
MENTION = "<@1160584449222774914>"
ITEM = re.compile(r"^\s*-\s*\[([ xX])\]\s*(.+?)\s*$")
STUDY = re.compile(r"순공[^0-9]*((?:\d+\s*시간)?\s*(?:\d+\s*분)?)")


def list_date(now):
    """새벽 4시 전이면 그저께... 가 아니라, 4시 이후 = 어제, 4시 전 = 그저께 (아직 '어제'가 안 끝났음)."""
    return now.date() - datetime.timedelta(days=1 if now.hour >= 4 else 2)


def build(day):
    path = os.path.join(WORKSPACE, "memory", f"{day.isoformat()}.md")
    try:
        lines = open(path).read().splitlines()
    except OSError:
        return None
    items, study = [], None
    for line in lines:
        m = ITEM.match(line)
        if m:
            items.append(("✅" if m.group(1) in "xX" else "❌", m.group(2)))
            continue
        s = STUDY.search(line)
        if s and s.group(1).strip():
            study = " ".join(s.group(1).split())
    if not items:
        return None
    out = [MENTION, f"📋 **{day.isoformat()}**", ""] + [f"- {mark} {text}" for mark, text in items]
    if study:
        out += ["", f"⏱️ **순공 시간:** {study}"]
    return "\n".join(out)


def already_posted(day):
    header = f"📋 **{day.isoformat()}**"
    return any(header in m["content"] for m in discord_once.recent_bot_messages(TODO_LOG, limit=20))


def main():
    if "--dry" not in sys.argv:
        delivery.clear_failed("03a85296-946d-4470-b2d3-043720cb1bd6")  # 실패 표시는 이번 실행이 실패할 때만 다시 생긴다
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry" in sys.argv
    now = datetime.datetime.now(KST)
    day = datetime.date.fromisoformat(args[0]) if args else list_date(now)
    text = build(day)
    if text is None:
        print("NO_REPLY" if not dry else f"{day}: 할 일 파일이 없거나 비어 있음 → 안 올림")
        return
    if already_posted(day):
        if not dry:
            try:
                import todo_log
                todo_log.repair()  # 김비서가 손으로 쓴 로그면 틀대로 고침
            except Exception:
                pass
        print("NO_REPLY" if not dry else f"{day}: 이미 todo-log에 있음 → 안 올림")
        return
    if dry:
        print(text)
        return
    since = datetime.datetime.combine(day, datetime.time(0, 0), tzinfo=KST)
    ok = discord_once.send_once(TODO_LOG, text, since)
    print("NO_REPLY")
    if not ok:
        delivery.mark_failed("03a85296-946d-4470-b2d3-043720cb1bd6")  # exit 1 대신: 오류 원문이 디스코드에 안 가게
        return


if __name__ == "__main__":
    main()
