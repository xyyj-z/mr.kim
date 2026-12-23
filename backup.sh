#!/bin/bash
# 김비서(OpenClaw) 자동 백업: ~/.openclaw 의 필요한 부분을 이 저장소로 복사하고 GitHub에 push 한다.
# 윈도우 WSL에서는 cron이 매일 23:00에 실행한다 (예전 맥에서는 launchd).
set -euo pipefail

SRC="$HOME/.openclaw"
REPO="$(cd "$(dirname "$0")" && pwd)"
export PATH="/usr/bin:/bin:/usr/sbin:/sbin"
export GIT_TERMINAL_PROMPT=0

echo "=== $(date '+%Y-%m-%d %H:%M:%S') 백업 시작"

# 1) 작업 폴더(성격·기억·일정·도구) — 비밀값과 캐시는 제외
mkdir -p "$REPO/workspace"
rsync -a --delete \
  --exclude '.git/' \
  --exclude 'nonexistent/' \
  --exclude '.neis_key' \
  --exclude '.env*' \
  --exclude '*.key' \
  --exclude '__pycache__/' \
  --exclude '.DS_Store' \
  "$SRC/workspace/" "$REPO/workspace/"

# 2) 설정 파일 — 토큰 값은 가린 사본만 저장
mkdir -p "$REPO/config"
/usr/bin/python3 -I - "$SRC/openclaw.json" "$REPO/config/openclaw.json" <<'PY'
import json, re, sys
src, dst = sys.argv[1], sys.argv[2]
data = json.load(open(src))
SECRET = re.compile(r"(token|secret|password|apikey|api_key)$", re.I)
def scrub(o):
    if isinstance(o, dict):
        return {k: ("<REDACTED>" if SECRET.search(k) and isinstance(v, str) else scrub(v)) for k, v in o.items()}
    if isinstance(o, list):
        return [scrub(v) for v in o]
    return o
json.dump(scrub(data), open(dst, "w"), ensure_ascii=False, indent=2)
open(dst, "a").write("\n")
PY

# 3) .env 는 키 이름만 남긴 견본으로 저장
if [ -f "$SRC/.env" ]; then
  sed -E 's/=.*/=/' "$SRC/.env" > "$REPO/config/env.example"
fi

# 4) 자동 작업(알림 등) 목록 — DB에 있으므로 Gateway에서 내보냄. 실행 시각 같은 상태값은 빼서 매일 쓸데없는 변경이 안 생기게 함
OPENCLAW="$HOME/.npm-global/bin/openclaw"
if [ -x "$OPENCLAW" ] && PATH="/usr/local/bin:$PATH" "$OPENCLAW" cron list --all --json --timeout 20000 > "$REPO/config/.automations.raw" 2>/dev/null; then
  /usr/bin/python3 -I - "$REPO/config/.automations.raw" "$REPO/config/automations.json" <<'PY'
import json, sys
jobs = json.load(open(sys.argv[1])).get("jobs", [])
RUNTIME = {"state", "nextRunAtMs", "lastRunAtMs", "lastRunStatus", "lastDelivered", "lastDeliveryStatus",
           "lastFailureNotificationDeliveryStatus", "status", "updatedAtMs", "configRevision", "createdAtMs"}
out = [{k: v for k, v in j.items() if k not in RUNTIME} for j in jobs]
json.dump(out, open(sys.argv[2], "w"), ensure_ascii=False, indent=2)
open(sys.argv[2], "a").write("\n")
PY
  echo "자동 작업 $(/usr/bin/python3 -I -c 'import json,sys;print(len(json.load(open(sys.argv[1]))))' "$REPO/config/automations.json")개 내보냄"
else
  echo "Gateway 응답 없음 — 자동 작업 목록은 이전 것 유지"
fi
rm -f "$REPO/config/.automations.raw"

# 5) 바뀐 게 있을 때만 커밋 & push
cd "$REPO"
git add -A
if git diff --cached --quiet; then
  echo "변경 없음 — 건너뜀"
else
  git commit -q -m "백업 $(date '+%Y-%m-%d %H:%M')"
  echo "커밋 완료"
fi
# 이전에 push 실패한 커밋이 있으면 이번에 같이 올라감
if [ -n "$(git rev-list origin/main..main 2>/dev/null || echo first)" ]; then
  # 다른 곳에서 올린 커밋(CLAUDE.md 등)이 있으면 먼저 받는다. 안 받으면 push가 거절됨
  if ! git pull -q --rebase origin main; then
    git rebase --abort 2>/dev/null || true
    echo "GitHub 내용을 받지 못함 — push 안 함 (커밋은 남아 있음)"
    exit 1
  fi
  git push -q -u origin main
  echo "push 완료"
fi
echo "=== 끝"
