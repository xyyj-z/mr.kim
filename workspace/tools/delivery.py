"""보낸 것으로 기록한 항목이 실제로 디스코드에 도착했는지 확인하는 도우미 (2026-11-10).

news.py, jobs.py는 출력한 기사·공고를 바로 '본 것'으로 기록한다. 그런데 디스코드 전송이
실패하면 (맥북이 막 깨서 연결 전 등) 그 항목은 다시는 안 보내진다. 그래서:
  1. 출력할 때 이번에 새로 보낸 id를 <seen 파일>.pending.json 에 같이 적어 둔다.
  2. 다음 실행 때, 그 목록을 적은 실행이 '전송됨(delivered)'이 아니면
     그 id들을 '본 것'에서 빼서 다시 새 항목으로 보낸다.
확인에 실패하면 아무것도 안 바꾼다 (같은 걸 두 번 보내는 것보다 낫다).
"""
import json
import os
import subprocess

OPENCLAW = os.path.expanduser("~/.npm-global/bin/openclaw")
ENV = dict(os.environ, PATH="/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin:" + os.environ.get("PATH", ""))


def _pending_path(seen_path):
    return seen_path + ".pending.json"


def pending_run_delivered(job_id, written_ms):
    """대기 목록을 쓴 바로 그 실행이 전송됐는지 본다. '가장 최근 실행'을 보면, 그 뒤에 중간에 끊긴 실행이
    있을 때 이미 보낸 뉴스를 못 보낸 걸로 착각해 또 보낸다 (2026-12-30에 전날 뉴스 6개가 다시 감)."""
    out = subprocess.run([OPENCLAW, "cron", "runs", job_id, "--limit", "30", "--json"],
                         capture_output=True, text=True, timeout=60, env=ENV).stdout
    data = json.loads(out[out.index("{"):], strict=False)
    runs = data.get("runs") or data.get("entries") or []
    return any(r.get("deliveryStatus") == "delivered" and
               r.get("runAtMs", 0) <= written_ms <= r.get("ts", 0) + 1000 for r in runs)


def restore_undelivered(seen, seen_path, job_id):
    """직전에 보낸 항목이 도착하지 않았으면 seen에서 빼고 돌려준다."""
    path = _pending_path(seen_path)
    try:
        with open(path) as f:
            pending = set(json.load(f))
        written_ms = os.path.getmtime(path) * 1000
    except (OSError, ValueError):
        return seen
    try:
        delivered = pending_run_delivered(job_id, written_ms)
    except Exception:
        return seen
    os.remove(path)
    return seen if delivered else seen - pending


def mark_pending(seen_path, ids):
    with open(_pending_path(seen_path), "w") as f:
        json.dump(sorted(ids), f, ensure_ascii=False)


# 가져오기 실패 표시 (2026-12-16). 실패해도 exit 1 하지 않는다: exit 1이면 OpenClaw가
# stdout/stderr 원문을 디스코드에 올려 버린다. 대신 여기 적어 두면 delivery_guard가 보고 다시 돌린다.
FAILED_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "memory", "fetch_failed.json")


def _load_failed():
    try:
        with open(FAILED_PATH) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def mark_failed(job_id):
    import time
    data = _load_failed()
    data[job_id] = int(time.time() * 1000)
    os.makedirs(os.path.dirname(FAILED_PATH), exist_ok=True)
    with open(FAILED_PATH, "w") as f:
        json.dump(data, f)


def clear_failed(job_id):
    data = _load_failed()
    if data.pop(job_id, None) is not None:
        with open(FAILED_PATH, "w") as f:
            json.dump(data, f)


def failed_since(job_id, since_ms):
    return _load_failed().get(job_id, 0) >= since_ms
