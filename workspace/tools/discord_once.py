"""디스코드 메시지를 '딱 한 번만' 보내고, 같은 메시지가 여러 번 올라가면 지우는 도우미 (2026-11-18).

왜 필요한가: 맥북이 잠자기/깨기를 오가며 네트워크가 끊겼다 붙었다 하면, OpenClaw가 실제로는
보내진 메시지를 '실패'로 알고 다시 보낸다. 11/18 22:10 자습실 알림이 3번, 11/13·11/17 채용 공고
오류 메시지가 2번씩 온 이유다.
  - send_once(): 보내기 전에 채널을 읽어서 이미 올라가 있으면 안 보낸다. 보낸 뒤 실제로 올라갔는지
    읽어서 확인하고, 안 올라갔을 때만 다시 보낸다.
  - delete_duplicates(): 김비서가 10분 안에 똑같은 메시지를 여러 번 올렸으면 첫 번째만 남기고 지운다.
"""
import datetime
import json
import os
import re
import subprocess
import time

OPENCLAW = os.path.expanduser("~/.npm-global/bin/openclaw")
ENV = dict(os.environ, PATH="/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin:" + os.environ.get("PATH", ""))
BOT_ID = "1563563273750581349"  # 김비서
ASSISTANT = "channel:1563761465314254948"
KST = datetime.timezone(datetime.timedelta(hours=9))


def _oc(*args, timeout=60):
    return subprocess.run([OPENCLAW, *args], capture_output=True, text=True, timeout=timeout, env=ENV)


def _find_messages(o):
    if isinstance(o, list) and o and isinstance(o[0], dict) and "content" in o[0]:
        return o
    if isinstance(o, dict):
        for v in o.values():
            r = _find_messages(v)
            if r:
                return r
    return None


def recent_bot_messages(target, limit=30):
    out = _oc("message", "read", "--channel", "discord", "-t", target, "--limit", str(limit), "--json").stdout
    data = json.loads(out[out.index("{"):], strict=False)
    msgs = []
    for m in _find_messages(data) or []:
        if str((m.get("author") or {}).get("id")) != BOT_ID:
            continue
        ts = datetime.datetime.fromisoformat(str(m["timestamp"]).replace("Z", "+00:00"))
        msgs.append({"id": str(m["id"]), "content": (m.get("content") or "").strip(), "ts": ts})
    return msgs


MENTION_RE = re.compile(r"<@!?\d+>")


def core(text):
    """멘션과 공백을 뺀 본문. OpenClaw가 `message send` 앞에 멘션 줄을 자동으로 붙이기 때문에
    (11/19 22:21에 이걸 몰라서 '이미 보냄' 확인이 안 맞고 자습실 알림이 4번 갔다) 본문만 비교한다."""
    return " ".join(MENTION_RE.sub(" ", text).split())


def already_posted(target, text, since):
    want = core(text)
    return any(core(m["content"]) == want and m["ts"] >= since for m in recent_bot_messages(target))


def send_once(target, text, since, attempts=4, until=None):
    """since 이후에 같은 메시지가 없을 때만 보낸다. 올라간 게 확인되면 True.
    until을 주면 그 시각부터는 (다시 보내기 포함) 보내지 않는다."""
    for i in range(attempts):
        try:
            if already_posted(target, text, since):
                return True
        except Exception:
            pass  # 읽기 실패: 다음 시도에서 다시 확인
        else:
            if until and datetime.datetime.now(KST) >= until:
                return False
            try:
                _oc("message", "send", "--channel", "discord", "-t", target, "-m", text, timeout=40)
            except Exception:
                pass
        time.sleep(10 * (i + 1))
    try:
        return already_posted(target, text, since)
    except Exception:
        return False


def delete_duplicates(target=ASSISTANT, window_min=10, dry=False):
    """10분 안에 올라온 똑같은 김비서 메시지 중 첫 번째만 남기고 지운다. 지운 개수를 돌려준다."""
    msgs = sorted(recent_bot_messages(target, limit=50), key=lambda m: m["ts"])
    cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=24)
    kept, removed = [], 0
    for m in msgs:
        if m["ts"] < cutoff or not m["content"]:
            continue
        dup = any(core(k["content"]) == core(m["content"]) and
                  m["ts"] - k["ts"] <= datetime.timedelta(minutes=window_min) for k in kept)
        if dup:
            removed += 1
            if not dry:
                _oc("message", "delete", "--channel", "discord", "-t", target, "--message-id", m["id"])
        else:
            kept.append(m)
    return removed
