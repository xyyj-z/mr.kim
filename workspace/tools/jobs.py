#!/usr/bin/env python3
"""고졸 채용 공고 알리미 — 공기업(잡알리오) + 금융권(뉴스).

- 잡알리오(job.alio.go.kr): 공공기관 공고 중 학력 '고졸' 지원 가능 공고 (기간제 등 단순 비정규직은 제외)
- 공고마다 직무(🗂️ 사무 / 💻 전산 / 그 외)를 잡알리오 상세 페이지에서 읽어 표시 (2026-12-29, 영재 요청)
- 구글 뉴스: 은행·금융권 고졸/특성화고/마이스터고 채용 기사 (시중은행은 잡알리오에 안 올라옴)

사용법:
  python3 tools/jobs.py           새로 올라온 것만 출력하고 '본 공고'로 기록 (없으면 '새 공고 없음' 한 줄, 조회 실패면 NO_REPLY + 종료 코드 1)
  python3 tools/jobs.py --all     지금 진행 중인 공고 전체 출력 (기록 안 함)
  python3 tools/jobs.py --dry     새 공고 출력만 하고 기록은 안 함 (테스트용)
"""
import datetime
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import delivery  # noqa: E402
import discord_once  # noqa: E402

KST = datetime.timezone(datetime.timedelta(hours=9))
WORKSPACE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEEN_PATH = os.path.join(WORKSPACE, "memory", "jobs_seen.json")
JOB_ALERT = "00b22994-2ce4-4dc1-b732-97f5c7f6ad34"  # 이 스크립트를 돌리는 자동 작업
ERROR_LOG = os.path.expanduser("~/.openclaw/logs/jobs_errors.log")  # 백업(공개 저장소)에는 안 들어가는 곳
MENTION = "<@1160584449222774914>"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}
MAX_CHARS = 1900  # 디스코드 메시지 한도(2000자) 안으로

ALIO_LIST = "https://job.alio.go.kr/recruit.do"
ALIO_VIEW = "https://job.alio.go.kr/recruitview.do?idx="
# 금융 공기업 표시용 (기관명에 들어가면 💰)
FINANCE_ORG = re.compile(r"은행|금융|신용보증|기술보증|예금보험|자산관리|주택금융|무역보험|예탁결제|증권|투자공사|벤처투자|캠코|신보")
NOT_FINANCE_ORG = re.compile(r"공공조직은행")  # 이름에 '은행'이 있지만 금융기관이 아님

# 한 검색어에 조건을 몰아넣으면 결과가 거의 안 나와서 짧은 검색어 여러 개로 나눔
NEWS_QUERIES = ["은행 고졸 채용", "은행 특성화고 채용", "금융 고졸 채용", "보험 고졸 채용",
                "증권 고졸 채용", "신용보증 고졸 채용", "새마을금고 고졸 채용", "농협 고졸 채용",
                "은행 직업계고 채용", "한국은행 고졸 채용", "금융감독원 고졸 채용"]  # 한국은행·금감원은 잡알리오에 없음
NEWS_DAYS = 14
NEWS_MUST_SCHOOL = re.compile(r"고졸|특성화고|마이스터고|직업계고|고교\s*졸업|고등학교")
NEWS_MUST_HIRE = re.compile(r"채용|모집|공채|선발|원서")
NEWS_MUST_FIN = re.compile(r"은행|금융|증권|보험|신협|새마을금고|농협|수협|카드|캐피탈|신보|보증")
NEWS_EXCLUDE = re.compile(r"합격|후기|승진|특진|박람회|으뜸기업|개교|졸업생|배출")


def fetch(url, tries=3):
    req = urllib.request.Request(url, headers=UA)
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                return r.read().decode("utf-8", errors="replace")
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(3 * (i + 1))


def log_errors(errors):
    """왜 실패했는지 남긴다 (2026-12-30에 4번 실패했는데 이유가 안 남아 있었다)."""
    try:
        with open(ERROR_LOG, "a") as f:
            for e in errors:
                f.write(f"{datetime.datetime.now(KST):%Y-%m-%d %H:%M:%S} {e}\n")
    except OSError:
        pass


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def alio_jobs():
    """잡알리오 진행중 + 고졸(R7030, 중복조건) 공고."""
    jobs = []
    for page in range(1, 6):
        q = urllib.parse.urlencode({"pageNo": page, "pageSet": 50, "ing": 2,
                                    "education": "R7030", "eduType": "multi"})
        s = fetch(f"{ALIO_LIST}?{q}")
        start = s.find("<tbody>", s.find("채용제목"))
        body = s[start:s.find("</tbody>", start)]
        rows = re.findall(r"<tr>(.*?)</tr>", body, re.S)
        if not rows:
            break
        for r in rows:
            m = re.search(r"recruitview\.do\?idx=(\d+)", r)
            tds = [clean(x) for x in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
            if not m or len(tds) < 8:
                continue
            title, org, place, kind, reg, due = tds[2], tds[3], tds[4], tds[5], tds[6], tds[7]
            if kind.strip() == "비정규직":  # 기간제·대체근로 등은 제외
                continue
            jobs.append({
                "id": "alio:" + m.group(1),
                "org": org,
                "title": title,
                "place": place,
                "kind": kind,
                "due": due,
                "url": ALIO_VIEW + m.group(1),
                "finance": bool(FINANCE_ORG.search(org)) and not NOT_FINANCE_ORG.search(org),
            })
        if len(rows) < 50:
            break
    return jobs


def detail_cell(page, name):
    """상세 페이지 표에서 name 칸의 값들을 쉼표로 나눠 돌려준다."""
    m = re.search(r"<th[^>]*>\s*" + re.escape(name) + r"\s*</th>\s*<td[^>]*>(.*?)</td>", page, re.S)
    return [x.strip() for x in clean(m.group(1)).split(",") if x.strip()] if m else []


def job_field(page):
    """'표준직무(NCS)'와 '근무분야' 칸으로 직무를 정한다. 못 찾으면 빈 문자열."""
    ncs, field = detail_cell(page, "표준직무(NCS)"), detail_cell(page, "근무분야")
    out = []
    if "경영.회계.사무" in ncs or any(re.search(r"사무|행정", f) for f in field):
        out.append("🗂️ 사무")
    if "정보통신" in ncs or any("전산" in f for f in field):
        out.append("💻 전산")
    other = [n.replace(".", "·") for n in ncs if n not in ("경영.회계.사무", "정보통신")]
    if not ncs and not out:
        other = field
    if other:
        out.append("그 외 " + ", ".join(other[:3]) + (f" 등 {len(other)}개" if len(other) > 3 else ""))
    return " / ".join(out)


def add_fields(alio):
    """보여 줄 공고에만 직무를 붙인다. 조회에 실패해도 공고 알림은 그대로 나간다."""
    def one(j):
        try:
            j["field"] = job_field(fetch(j["url"], tries=1))
        except Exception:
            j["field"] = ""
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(one, alio[:20]))  # 메시지 길이 때문에 어차피 20건은 다 못 보여 준다


def news_jobs():
    """은행·금융권 고졸 채용 뉴스. 같은 소식(첫 단어 = 보통 기관명, 같은 달)은 하나만."""
    items = {}
    for query in NEWS_QUERIES:
        q = urllib.parse.quote(f"{query} when:{NEWS_DAYS}d")
        xml = fetch(f"https://news.google.com/rss/search?q={q}&hl=ko&gl=KR&ceid=KR:ko")
        for it in ET.fromstring(xml).iter("item"):
            title = it.findtext("title") or ""
            if not (NEWS_MUST_SCHOOL.search(title) and NEWS_MUST_HIRE.search(title) and NEWS_MUST_FIN.search(title)):
                continue
            if NEWS_EXCLUDE.search(title):
                continue
            try:
                d = datetime.datetime.strptime((it.findtext("pubDate") or "")[:25], "%a, %d %b %Y %H:%M:%S")
            except ValueError:
                continue
            first = re.split(r"[\s,·…]", re.sub(r"^\[[^\]]*\]\s*", "", title), maxsplit=1)[0]
            key = f"news:{first}:{d:%Y-%m}"
            if key not in items:
                items[key] = {"id": key, "title": title, "date": f"{d:%m.%d}", "url": it.findtext("link")}
    return list(items.values())


def load_seen():
    try:
        with open(SEEN_PATH) as f:
            return set(json.load(f))
    except (OSError, ValueError):
        return set()


def save_seen(seen):
    os.makedirs(os.path.dirname(SEEN_PATH), exist_ok=True)
    with open(SEEN_PATH, "w") as f:
        json.dump(sorted(seen), f, ensure_ascii=False, indent=0)


def alerted_today():
    """오늘 공고 알림이 이미 올라갔으면 True. 밀린 실행과 delivery-guard의 재실행이 겹쳐
    '새 공고 없음'이 두 번 간 일이 있다 (2026-12-29). 확인에 실패하면 False (안 보내는 것보다 낫다)."""
    now = datetime.datetime.now(KST)
    # 18시 전 실행은 전날 밀린 알림이라, 그것 때문에 18시 알림을 건너뛰지는 않는다
    since = now.replace(hour=18 if now.hour >= 18 else 0, minute=0, second=0, microsecond=0)
    try:
        return any(m["ts"] >= since and "새로 올라온 고졸 채용 공고가" in m["content"]
                   for m in discord_once.recent_bot_messages(discord_once.ASSISTANT))
    except Exception:
        return False


def kind_rank(kind):
    """정규직 → 무기계약직 → 청년인턴 → 그 외 순서."""
    for i, k in enumerate(["정규직", "무기계약직", "청년인턴"]):
        if kind.startswith(k):
            return i
    return 3


def render(alio, news, header, ongoing=()):
    """ongoing: 새 공고 뒤에 이어서 보여 줄, 전부터 진행 중인 공고 (매일 보내 달라는 영재 요청, 2026-12-30)."""
    add_fields(list(alio) + list(ongoing))
    lines = [header]

    def add_jobs(title, jobs):
        if not jobs:
            return
        lines.append(title)
        for j in sorted(jobs, key=lambda j: (not j["finance"], kind_rank(j["kind"]))):
            star = "💰 " if j["finance"] else ""
            lines.append(f"• {star}**{j['org']}** — {j['title']}\n"
                         f"  직무: {j.get('field') or '공고문에서 확인'}\n"
                         f"  {j['kind']} · {j['place']} · 마감 {j['due']}\n  <{j['url']}>")

    add_jobs("\n**🏢 공기업 (잡알리오 · 고졸 지원 가능)**", alio)
    if news:
        lines.append("\n**🏦 금융권 소식 (뉴스)**")
        for n in news:
            lines.append(f"• {n['title']} ({n['date']})\n  <{n['url']}>")
    add_jobs(f"\n**📋 전부터 진행 중인 공고 ({len(ongoing)}건)**", ongoing)
    lines.append("\n_💰 = 금융 공기업 · 직무별 지원 자격(고졸 가능한지)은 공고문에서 꼭 확인!_")

    out, used = [], 0
    for i, line in enumerate(lines):
        if used + len(line) + 1 > MAX_CHARS:
            rest = sum(1 for l in lines[i:] if l.startswith("•"))
            out.append(f"…외 {rest}건 더 있어요. 전체 목록: <{ALIO_LIST}?ing=2&education=R7030&eduType=multi>")
            break
        out.append(line)
        used += len(line) + 1
    return "\n".join(out)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "--new"
    errors, alio_ok = [], True
    try:
        alio = alio_jobs()
    except Exception as e:  # 한 쪽이 실패해도 다른 쪽은 알려줌
        alio, alio_ok, errors = [], False, errors + [f"잡알리오 조회 실패: {type(e).__name__} {e}"]
    try:
        news = news_jobs()
    except Exception as e:
        news, errors = [], errors + [f"뉴스 조회 실패: {type(e).__name__} {e}"]
    if errors:
        log_errors(errors)

    if mode == "--all":
        print(render(alio, news, f"📋 지금 진행 중인 고졸 채용 공고 ({len(alio)}건)"))
        for e in errors:
            print(f"⚠️ {e}")
        return

    seen = load_seen()
    if mode != "--dry":
        seen = delivery.restore_undelivered(seen, SEEN_PATH, JOB_ALERT)
    if mode != "--dry":
        # 잡알리오가 안 되면 실패 표시 → delivery-guard가 다시 실행한다. 뉴스만 안 되면 공고는 그대로 알린다.
        (delivery.clear_failed if alio_ok else delivery.mark_failed)(JOB_ALERT)
    new_alio = [j for j in alio if j["id"] not in seen]
    new_news = [n for n in news if n["id"] not in seen]
    if not new_alio and not new_news:
        if not alio_ok:
            print("NO_REPLY")
            # 인터넷이 끊겼을 때 오류 문구만 보내지 않는다. 실패로 끝내면 delivery-guard가
            # 15분 뒤 다시 실행한다 (11/13·11/17에 오류 문구만 간 일 때문에, 2026-11-19).
            # exit 1 하면 OpenClaw가 오류 원문을 디스코드에 올린다 (12/15 18:00). 실패 표시만 남기고 조용히 끝낸다.
            return
        if mode != "--dry" and alerted_today():
            print("NO_REPLY")
            return
        # 새 공고가 없는 날에도 새로 없음을 알리고, 진행 중인 공고 목록을 함께 보낸다 (영재 요청, 2026-12-30)
        today = datetime.datetime.now(KST).strftime("%m월 %d일")
        header = f"{MENTION} 🎩 {today}에는 새로 올라온 고졸 채용 공고가 없어요."
        # 이미 보낸 뉴스는 다시 넣지 않는다
        print(render([], [], header, alio) if alio else header + " 지금 진행 중인 공고도 없어요.")
        if mode != "--dry":
            save_seen(seen | {j["id"] for j in alio} | {n["id"] for n in news})
        return

    today = datetime.datetime.now(KST).strftime("%m월 %d일")
    print(render(new_alio, new_news,
                 f"{MENTION} 🎩 {today} 새로 올라온 고졸 채용 공고가 있어요! (공기업 {len(new_alio)} · 금융 소식 {len(new_news)})",
                 [j for j in alio if j["id"] in seen]))
    for e in errors:
        pass  # 한쪽만 실패하면 공고는 보내고 오류 문구는 안 보낸다 (stderr도 디스코드에 갈 수 있어 안 씀)
    if mode != "--dry":
        save_seen(seen | {j["id"] for j in alio} | {n["id"] for n in news})
        delivery.mark_pending(SEEN_PATH, {j["id"] for j in new_alio} | {n["id"] for n in new_news})


if __name__ == "__main__":
    main()
