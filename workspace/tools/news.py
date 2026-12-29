#!/usr/bin/env python3
"""고용24 취업뉴스에 새로 올라온 기사를 전부 링크로 보낸다 (영재 요청, 2026-11-05).

매일 08:00 자동 작업이 실행한다. 최근 3일 안에 올라온 기사 중 아직 안 보낸 것을
전부 보낸다 (월요일엔 주말 기사까지). 보낸 기사는 memory/news_seen.json에 기록해서
다시 보내지 않는다. 새 기사가 없으면 NO_REPLY를 출력한다.

사용법:
  python3 tools/news.py          새 기사 전부 출력 + 보낸 것으로 기록 (자동 작업용)
  python3 tools/news.py --all    가장 최근 날짜 기사 전부 출력, 기록 안 함 (채팅에서 물어볼 때)
  python3 tools/news.py --dry    새 기사 전부 출력, 기록 안 함 (테스트용)
  python3 tools/news.py --wait   아침 브리핑이 먼저 도착할 때까지 기다린 뒤 --new와 같음 (08:00 자동 작업용)

08:00에는 브리핑과 뉴스가 같이 시작하는데, 영재는 뉴스가 브리핑 뒤에 오길 원한다 (2026-11-05).
--wait는 브리핑 자동 작업의 오늘 실행이 끝날 때까지 20초마다 확인하고, 30분이 지나면 그냥 보낸다.
노트북이 자다 깨서 늦게 실행됐을 때는 2분만 기다린다 (2026-12-29). OpenClaw는 밀린 작업이 많으면 5개를 먼저
돌리고 나머지는 그게 다 끝난 뒤에 돌린다. 뉴스가 먼저, 브리핑이 나중 묶음이면 서로 기다리느라 공고까지 20분 늦었다.
"""
import datetime
import html
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

import delivery

LIST_URL = ("https://www.work24.go.kr/wk/r/g/1110/retrieveEmpNewsList.do"
            "?currentPageNo=1&recordCountPerPage=100&searchIntrstCoYn=N")
DETAIL_URL = "https://www.work24.go.kr/wk/r/g/1110/retrieveEmpNewsDtl.do?newsId={}&rprsArtcYn=N"
LOOKBACK_DAYS = 3
KST = datetime.timezone(datetime.timedelta(hours=9))
MENTION = "<@1160584449222774914>"
OPENCLAW = os.path.expanduser("~/.npm-global/bin/openclaw")
BRIEFING_JOB = "93e280a1-8f90-47e5-bba9-5486803e435e"  # 아침 8시 할 일 체크
NEWS_JOB = "91964ef6-6dcd-41cd-9c1f-43b856c0621b"  # 이 스크립트를 돌리는 자동 작업
WAIT_LIMIT_S = 30 * 60
LATE_WAIT_LIMIT_S = 2 * 60  # 08:10 이후에 시작했을 때 (밀린 실행)
SEEN_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "memory", "news_seen.json")

# 일반 목록의 기사 한 개는 <div class="box_line"> 블록이다. 블록 안의 첫 제목 링크
# (fn_detail(...,'N')) 뒤에 언론사, 날짜 span이 온다. 두 번째 링크는 본문 미리보기라 쓰지 않는다.
BLOCK_START = '<div class="box_line">'
TITLE = re.compile(r"fn_detail\('([\d.]+)','N'\);return false;;\">\s*([^<]*?)\s*</a>", re.S)
META = re.compile(
    r'<span class="item s1_r">([^<]*)</span>\s*<span class="item s1_r">(\d{4}-\d{2}-\d{2})</span>')


def fetch_news():
    req = urllib.request.Request(LIST_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        page = resp.read().decode("utf-8", "replace")
    news, ids = [], set()
    for block in page.split(BLOCK_START)[1:]:
        title, meta = TITLE.search(block), META.search(block)
        if not title or not meta or not title.group(2) or title.group(1) in ids:
            continue
        ids.add(title.group(1))
        news.append({"id": title.group(1), "title": html.unescape(" ".join(title.group(2).split())),
                     "press": meta.group(1).strip(), "date": meta.group(2)})
    return news  # 사이트 순서 그대로 = 최신순


def load_seen():
    try:
        with open(SEEN_PATH) as f:
            return set(json.load(f))
    except (OSError, ValueError):
        return set()


def save_seen(seen):
    os.makedirs(os.path.dirname(SEEN_PATH), exist_ok=True)
    with open(SEEN_PATH, "w") as f:
        json.dump(sorted(seen)[-500:], f, ensure_ascii=False, indent=1)


def briefing_done_today():
    """아침 브리핑 자동 작업이 오늘 08:00 이후 실행을 마쳤으면 True."""
    env = dict(os.environ, PATH="/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin:" + os.environ.get("PATH", ""))
    out = subprocess.run([OPENCLAW, "cron", "runs", BRIEFING_JOB, "--limit", "1", "--json"],
                         capture_output=True, text=True, timeout=60, env=env).stdout
    data = json.loads(out[out.index("{"):])
    runs = data.get("runs") or data.get("entries") or []
    if not runs:
        return False
    today_8 = datetime.datetime.now(KST).replace(hour=8, minute=0, second=0, microsecond=0)
    run = runs[0]
    return run.get("action") == "finished" and run.get("runAtMs", 0) >= today_8.timestamp() * 1000


def wait_for_briefing():
    now = datetime.datetime.now(KST)
    on_time = datetime.time(8, 0) <= now.time() < datetime.time(8, 10)
    deadline = time.time() + (WAIT_LIMIT_S if on_time else LATE_WAIT_LIMIT_S)
    while time.time() < deadline:
        try:
            if briefing_done_today():
                time.sleep(5)  # 디스코드 전송이 끝날 여유
                return
        except Exception:
            pass  # 확인 실패는 다시 시도, 30분 지나면 그냥 보낸다
        time.sleep(20)


def render(items):
    lines = [f"{MENTION} 📰 새 취업뉴스 {len(items)}개"]
    day = None
    for n in items:
        if n["date"] != day:
            day = n["date"]
            lines += ["", f"🗓️ **{day[5:].replace('-', '/')}**"]
        lines.append(f"- {n['title']} ({n['press']})")
        lines.append(f"<{DETAIL_URL.format(n['id'])}>")
    return "\n".join(lines)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "--new"
    if mode == "--wait":
        wait_for_briefing()
    try:
        news = fetch_news()
    except Exception as e:
        # 오류 문구를 보내지 않고 실패로 끝낸다. delivery-guard가 15분 뒤 다시 실행한다 (2026-11-19).
        # exit 1 하면 OpenClaw가 오류 원문을 디스코드에 올린다. 실패 표시만 남기고 조용히 끝낸다 (2026-12-16).
        print("NO_REPLY")
        if mode in ("--new", "--wait"):
            delivery.mark_failed(NEWS_JOB)
        return
    if mode in ("--new", "--wait"):
        delivery.clear_failed(NEWS_JOB)
    if mode == "--all":
        latest = [n for n in news if news and n["date"] == news[0]["date"]]
        print(render(latest) if latest else "기사를 찾지 못했어요.")
        return
    seen = load_seen()
    if mode != "--dry":
        seen = delivery.restore_undelivered(seen, SEEN_PATH, NEWS_JOB)
    since = (datetime.datetime.now(KST).date() - datetime.timedelta(days=LOOKBACK_DAYS)).isoformat()
    fresh = [n for n in news if n["id"] not in seen and n["date"] >= since]
    if not fresh:
        print("NO_REPLY")
        return
    print(render(fresh))
    if mode != "--dry":
        save_seen(seen | {n["id"] for n in fresh})
        delivery.mark_pending(SEEN_PATH, {n["id"] for n in fresh})


if __name__ == "__main__":
    main()
