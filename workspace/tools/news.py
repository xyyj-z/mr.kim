#!/usr/bin/env python3
"""고용24 취업뉴스에 새로 올라온 기사를 전부 링크로 보낸다 (영재 요청, 2026-11-05).

매일 08:00 자동 작업이 실행한다. 최근 3일 안에 올라온 기사 중 아직 안 보낸 것을
전부 보낸다 (월요일엔 주말 기사까지). 보낸 기사는 memory/news_seen.json에 기록해서
다시 보내지 않는다. 새 기사가 없으면 NO_REPLY를 출력한다.

사용법:
  python3 tools/news.py          새 기사 전부 출력 + 보낸 것으로 기록 (자동 작업용)
  python3 tools/news.py --all    가장 최근 날짜 기사 전부 출력, 기록 안 함 (채팅에서 물어볼 때)
  python3 tools/news.py --dry    새 기사 전부 출력, 기록 안 함 (테스트용)
"""
import datetime
import html
import json
import os
import re
import sys
import urllib.request

LIST_URL = ("https://www.work24.go.kr/wk/r/g/1110/retrieveEmpNewsList.do"
            "?currentPageNo=1&recordCountPerPage=100&searchIntrstCoYn=N")
DETAIL_URL = "https://www.work24.go.kr/wk/r/g/1110/retrieveEmpNewsDtl.do?newsId={}&rprsArtcYn=N"
LOOKBACK_DAYS = 3
KST = datetime.timezone(datetime.timedelta(hours=9))
MENTION = "<@1160584449222774914>"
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
    try:
        news = fetch_news()
    except Exception as e:
        print(f"{MENTION} 📰 고용24 취업뉴스를 못 불러왔어요 ({type(e).__name__}). 나중에 다시 확인해 주세요.")
        return
    if mode == "--all":
        latest = [n for n in news if news and n["date"] == news[0]["date"]]
        print(render(latest) if latest else "기사를 찾지 못했어요.")
        return
    seen = load_seen()
    since = (datetime.datetime.now(KST).date() - datetime.timedelta(days=LOOKBACK_DAYS)).isoformat()
    fresh = [n for n in news if n["id"] not in seen and n["date"] >= since]
    if not fresh:
        print("NO_REPLY")
        return
    print(render(fresh))
    if mode != "--dry":
        save_seen(seen | {n["id"] for n in fresh})


if __name__ == "__main__":
    main()
