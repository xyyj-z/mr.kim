#!/usr/bin/env python3
"""todo-log💻 채널에 그날 로그를 '정해진 틀 그대로' 올리거나 고친다. 김비서는 todo-log를 직접 쓰지 말고
반드시 이 스크립트를 실행한다 (2026-11-23: 김비서가 메모 파일을 그대로 베껴 '[ ]' 모양으로 올린 일 때문).

  python3 tools/todo_log.py YYYY-MM-DD                 메모 파일 내용으로 올림 (이미 있으면 그 메시지를 고침)
  python3 tools/todo_log.py YYYY-MM-DD --study "5시간 30분"   순공 시간을 메모 파일에 적고 올림/고침
  python3 tools/todo_log.py YYYY-MM-DD --dry           올릴 내용만 보여줌

- 날짜는 할 일 리스트의 날짜다 (자정 넘어서 올려도 전날 날짜).
- 한 일/못 한 일은 memory/YYYY-MM-DD.md 의 [x] / [ ] 로 정해진다. 먼저 메모 파일을 고친 다음 실행할 것.
- 그 날짜 로그가 이미 채널에 있으면 새로 올리지 않고 그 메시지를 고친다 (중복 없음).
"""
import datetime
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import discord_once  # noqa: E402
import todo_autolog  # noqa: E402

STUDY_LINE = re.compile(r"^.*순공.*$", re.M)


def set_study(day, study):
    path = os.path.join(todo_autolog.WORKSPACE, "memory", f"{day.isoformat()}.md")
    text = open(path).read()
    line = f"⏱️ **순공 시간:** {study}"
    text = STUDY_LINE.sub(line, text) if STUDY_LINE.search(text) else text.rstrip("\n") + f"\n\n{line}\n"
    with open(path, "w") as f:
        f.write(text)


def find_existing(day):
    header = f"📋 **{day.isoformat()}**"
    for m in discord_once.recent_bot_messages(todo_autolog.TODO_LOG, limit=30):
        if header in m["content"]:
            return m["id"]
    return None


HEADER_RE = re.compile(r"📋 \*\*(\d{4}-\d{2}-\d{2})\*\*")


def edit(message_id, text):
    r = subprocess.run([discord_once.OPENCLAW, "message", "edit", "--channel", "discord", "-t",
                        todo_autolog.TODO_LOG, "--message-id", message_id, "-m", text],
                       capture_output=True, text=True, timeout=60, env=discord_once.ENV)
    return r.returncode == 0


def repair(days=7, dry=False):
    """최근 todo-log 중 정해진 틀과 다른 것(김비서가 손으로 쓴 것)을 메모 파일 기준으로 고친다.
    같은 날짜 로그가 여러 개면 가장 오래된 것만 남기고 나머지는 지운다. 고친 날짜 목록을 돌려준다."""
    today = datetime.datetime.now(todo_autolog.KST).date()
    by_day = {}
    for m in discord_once.recent_bot_messages(todo_autolog.TODO_LOG, limit=40):
        h = HEADER_RE.search(m["content"])
        if not h:
            continue
        day = datetime.date.fromisoformat(h.group(1))
        if (today - day).days <= days:
            by_day.setdefault(day, []).append(m)
    fixed = []
    for day, msgs in by_day.items():
        msgs.sort(key=lambda m: int(m["id"]))
        text = todo_autolog.build(day)
        if text is None:
            continue
        if "순공" not in text and re.search(r"순공", msgs[0]["content"]) and dry:
            continue
        if text is None:
            continue
        keep, extra = msgs[0], msgs[1:]
        posted = re.search(r"순공 시간:?\**:?\s*(.+)", keep["content"])
        if posted and "순공" not in text and not dry:
            set_study(day, posted.group(1).strip())  # 메모 파일에 없던 순공 시간을 잃지 않게
            text = todo_autolog.build(day)
        if discord_once.core(keep["content"]) != discord_once.core(text):
            fixed.append(str(day))
            if not dry:
                edit(keep["id"], text)
        for m in extra:
            fixed.append(f"{day} 중복 삭제")
            if not dry:
                subprocess.run([discord_once.OPENCLAW, "message", "delete", "--channel", "discord", "-t",
                                todo_autolog.TODO_LOG, "--message-id", m["id"]],
                               capture_output=True, text=True, timeout=60, env=discord_once.ENV)
    return fixed


def main():
    args = sys.argv[1:]
    if args and args[0] == "--repair":
        print(repair(dry="--dry" in args))
        return
    if not args or args[0].startswith("--"):
        print(__doc__)
        sys.exit(2)
    day = datetime.date.fromisoformat(args[0])
    dry = "--dry" in args
    if "--study" in args:
        study = args[args.index("--study") + 1].strip()
        if not dry:
            set_study(day, study)
    text = todo_autolog.build(day)
    if text is None:
        print(f"memory/{day}.md 에 할 일이 없어서 올리지 않았어.")
        sys.exit(1)
    if dry:
        print(text)
        return
    existing = find_existing(day)
    if existing:
        ok = edit(existing, text)
        action = "이미 있던 로그를 고쳤어"
    else:
        since = datetime.datetime.combine(day, datetime.time(0, 0), tzinfo=todo_autolog.KST)
        ok = discord_once.send_once(todo_autolog.TODO_LOG, text, since)
        action = "새로 올렸어"
    if not ok:
        print("todo-log 전송에 실패했어. 잠시 뒤 다시 실행해 줘.")
        sys.exit(1)
    print(f"todo-log💻에 {day} 로그를 {action}:\n{text}")


if __name__ == "__main__":
    main()
