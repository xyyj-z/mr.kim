"""보낸 것으로 기록한 항목이 실제로 디스코드에 도착했는지 확인하는 도우미 (2026-11-10).

news.py, jobs.py는 출력한 기사·공고를 바로 '본 것'으로 기록한다. 그런데 디스코드 전송이
실패하면 (맥북이 막 깨서 연결 전 등) 그 항목은 다시는 안 보내진다. 그래서:
  1. 출력할 때 이번에 새로 보낸 id를 <seen 파일>.pending.json 에 같이 적어 둔다.
  2. 다음 실행 때, 이 자동 작업의 직전 실행이 '전송됨(delivered)'이 아니면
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


def last_run_delivered(job_id):
    out = subprocess.run([OPENCLAW, "cron", "runs", job_id, "--limit", "1", "--json"],
                         capture_output=True, text=True, timeout=60, env=ENV).stdout
    data = json.loads(out[out.index("{"):], strict=False)
    runs = data.get("runs") or data.get("entries") or []
    return bool(runs) and runs[0].get("deliveryStatus") == "delivered"


def restore_undelivered(seen, seen_path, job_id):
    """직전에 보낸 항목이 도착하지 않았으면 seen에서 빼고 돌려준다."""
    path = _pending_path(seen_path)
    try:
        with open(path) as f:
            pending = set(json.load(f))
    except (OSError, ValueError):
        return seen
    try:
        delivered = last_run_delivered(job_id)
    except Exception:
        return seen
    os.remove(path)
    return seen if delivered else seen - pending


def mark_pending(seen_path, ids):
    with open(_pending_path(seen_path), "w") as f:
        json.dump(sorted(ids), f, ensure_ascii=False)
