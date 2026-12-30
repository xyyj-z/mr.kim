#!/usr/bin/env python3
"""자동 메시지 4개가 오늘 실제로 도착했는지 확인하고, 실패했으면 다시 실행한다 (2026-11-10, 영재 요청).

챙기는 것:
  - 08:00 아침 브리핑        (매일)
  - 08:00 취업뉴스           (매일)
  - 18:00 채용 공고          (매일)
  - 22:10 자습실 알림        (월~목)
  - 04:00 todo-log 자동 업로드 (매일, 2026-11-19 추가)

예전에 안 온 날의 원인: Gemini 시간 초과·사용량 초과(브리핑 11/3, 11/9), 맥북이 막 깨서
디스코드 연결 전에 보내다 실패(브리핑 11/4), 사이트가 느려서 시간 초과(채용 공고 11/6).
자동 작업 delivery-guard가 08~11시, 18~23시에 15분마다 이 스크립트를 실행한다.
맥북이 잠자기였다가 깨면 밀린 확인이 한 번 돈다.

각 작업마다, 예정 시각 10분 뒤부터 마감 시각까지:
  - 오늘 실행 중 '정상'이 하나라도 있으면 → 끝. 정상 = 디스코드에 전송됨, 또는
    보낼 게 없어서(NO_REPLY: 새 기사·공고 없음, 공휴일) 일부러 안 보냄
  - 지금 실행 중이면 → 다음 확인 때 다시 봄
  - 오늘 실행이 아예 없으면 → 맥북이 방금 깨서 스케줄러가 곧 돌릴 수 있으니 3분 뒤 다시 확인
  - 노트북이 막 깨서 스케줄러가 곧 돌리려고 줄 세워 둔 작업이면 → 건드리지 않고 다음 확인 때 다시 봄
    (이 스크립트가 기다리는 동안 그 작업도 기다려서, 재실행과 겹쳐 두 번 갔다. 2026-12-29)
  - 실패만 있으면 → 다시 실행 (작업마다 하루 최대 3번)
  - 사이트 조회 실패(fetch_failed.json)면 → 그날 될 때까지 다시 실행. 공고는 3번 넘게 안 되면 한 번 알린다
    (2026-12-30에 3번 만에 포기하고 아무 말도 안 해서 바꿨다)
뉴스·채용 공고는 전송에 실패한 항목을 다음 실행 때 다시 보낸다 (tools/delivery.py).
항상 NO_REPLY를 출력한다. 다시 실행된 작업이 원래 메시지를 보낸다.
매번 마지막에 #assistant에서 10분 안에 똑같이 두 번 이상 올라간 김비서 메시지를 찾아 첫 번째만 남기고
지운다 (네트워크가 끊겼다 붙을 때 OpenClaw가 같은 메시지를 다시 보내는 문제, 2026-11-18).

사용법: python3 tools/delivery_guard.py [--dry]   (--dry: 판단만 출력, 아무것도 실행 안 함)
"""
import datetime
import json
import os
import subprocess
import sys
import time

import discord_once

OPENCLAW = os.path.expanduser("~/.npm-global/bin/openclaw")
KST = datetime.timezone(datetime.timedelta(hours=9))
MAX_RETRIES_PER_DAY = 3
GRACE_MIN = 10
MAX_FETCH_RETRIES = 30  # 사이트 조회 실패는 아무것도 안 보낸 것이라, 그날 될 때까지 다시 해도 된다
JOB_ALERT = "00b22994-2ce4-4dc1-b732-97f5c7f6ad34"
FETCH_NOTICE = "채용 공고 사이트가 응답하지 않아서 오늘 공고를 아직 확인하지 못했어요. 될 때까지 계속 다시 해 볼게요. 🎩"
PENDING_MIN = 10  # 줄 세워진 작업을 이만큼은 스케줄러에 맡긴다
LOG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "memory", "delivery_guard.json")
ENV = dict(os.environ, PATH="/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin:" + os.environ.get("PATH", ""))

# (이름, 자동 작업 id, 예정 시각, 마감 시각, 요일(0=월))
JOBS = [
    ("아침 브리핑", "93e280a1-8f90-47e5-bba9-5486803e435e", (8, 0), (12, 0), range(7)),
    ("취업뉴스", "91964ef6-6dcd-41cd-9c1f-43b856c0621b", (8, 0), (12, 0), range(7)),
    ("채용 공고", "00b22994-2ce4-4dc1-b732-97f5c7f6ad34", (18, 0), (23, 59), range(7)),
    ("자습실 알림", "bcdbc59d-8c65-4d71-82a1-0c4116f4dd19", (22, 10), (22, 59), range(4)),
    ("todo-log 자동", "03a85296-946d-4470-b2d3-043720cb1bd6", (4, 0), (23, 59), range(7)),
]


def oc_json(*args):
    out = subprocess.run([OPENCLAW, *args], capture_output=True, text=True, timeout=90, env=ENV).stdout
    return json.loads(out[out.index("{"):], strict=False)


def at(now, hm):
    return now.replace(hour=hm[0], minute=hm[1], second=0, microsecond=0)


def run_ok(r):
    if r.get("deliveryStatus") == "delivered":
        return True
    summary = (r.get("summary") or "").strip()
    return r.get("status") == "ok" and summary in ("", "NO_REPLY")


def status(job_id, since_ms):
    """'ok' | 'running' | 'pending' | 'failed' | 'fetch-failed' | 'none'"""
    runs = oc_json("cron", "runs", job_id, "--limit", "10", "--json")
    runs = [r for r in (runs.get("runs") or runs.get("entries") or []) if r.get("runAtMs", 0) >= since_ms]
    import delivery
    fetch_failed = delivery.failed_since(job_id, since_ms)
    if fetch_failed:
        pass  # 스크립트가 가져오기 실패를 표시함 → 성공으로 보지 않는다
    elif any(run_ok(r) for r in runs):
        return "ok"
    job = oc_json("cron", "get", job_id, "--json")
    if isinstance((job.get("state") or {}).get("runningAtMs"), (int, float)):
        return "running"
    if runs:
        return "fetch-failed" if fetch_failed else "failed"
    next_ms, now_ms = (job.get("state") or {}).get("nextRunAtMs"), time.time() * 1000
    if isinstance(next_ms, (int, float)) and now_ms - PENDING_MIN * 60000 < next_ms < now_ms + 60000:
        return "pending"
    return "none"


def due_jobs(now):
    for name, job_id, start, end, days in JOBS:
        if now.weekday() in days and at(now, start) + datetime.timedelta(minutes=GRACE_MIN) <= now <= at(now, end):
            yield name, job_id, at(now, start).timestamp() * 1000


def load_log():
    try:
        with open(LOG_PATH) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def main():
    dry = "--dry" in sys.argv
    now = datetime.datetime.now(KST)
    jobs = list(due_jobs(now))
    states = {}
    for name, job_id, since in jobs:
        try:
            states[job_id] = status(job_id, since)
        except Exception as e:
            states[job_id] = f"check-error:{type(e).__name__}"
    if not dry and "none" in states.values():
        time.sleep(180)  # 방금 깬 경우 스케줄러가 밀린 작업을 먼저 돌리게 둔다
        for name, job_id, since in jobs:
            if states[job_id] == "none":
                try:
                    states[job_id] = status(job_id, since)
                except Exception as e:
                    states[job_id] = f"check-error:{type(e).__name__}"
    log = load_log()
    today = now.date().isoformat()
    day_log = log.setdefault(today, {})
    report = []
    for name, job_id, since in jobs:
        tries = day_log.get(job_id, 0)
        limit = MAX_FETCH_RETRIES if states[job_id] == "fetch-failed" else MAX_RETRIES_PER_DAY
        action = "rerun" if states[job_id] in ("none", "failed", "fetch-failed") and tries < limit else "skip"
        if states[job_id] == "fetch-failed" and job_id == JOB_ALERT and tries >= MAX_RETRIES_PER_DAY and not dry:
            try:  # send_once가 오늘 이미 보냈는지 확인하므로 한 번만 간다
                discord_once.send_once(discord_once.ASSISTANT, FETCH_NOTICE,
                                       datetime.datetime.fromtimestamp(since / 1000, KST))
            except Exception:
                pass
        if action == "rerun" and not dry:
            subprocess.run([OPENCLAW, "cron", "run", job_id], capture_output=True, text=True, timeout=90, env=ENV)
            day_log[job_id] = tries + 1
        report.append(f"{name}: {states[job_id]} (재실행 {tries}회) -> {action}")
    if not dry and any(day_log.values()):
        keep = (now.date() - datetime.timedelta(days=14)).isoformat()
        os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
        with open(LOG_PATH, "w") as f:
            json.dump({k: v for k, v in log.items() if k >= keep and v}, f, indent=1)
    try:
        removed = discord_once.delete_duplicates(dry=dry)
    except Exception as e:
        removed = f"확인 실패 {type(e).__name__}"
    report.append(f"중복 메시지 {'찾음' if dry else '지움'}: {removed}")
    try:
        import todo_log
        fixed = todo_log.repair(dry=dry)
    except Exception as e:
        fixed = f"확인 실패 {type(e).__name__}"
    report.append(f"todo-log 틀 {'다름' if dry else '고침'}: {fixed}")
    print("\n".join(report) if dry else "NO_REPLY")


if __name__ == "__main__":
    main()
