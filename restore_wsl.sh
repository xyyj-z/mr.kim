#!/bin/bash
# 김비서를 윈도우 WSL(Ubuntu)로 옮기는 스크립트. Ubuntu 안에서 실행: bash ~/.openclaw-backup/restore_wsl.sh
# 키 3개는 화면에 안 보이게 입력받아 ~/.openclaw/.env 에만 저장한다. 다시 실행해도 안전하다.
set -euo pipefail
export PATH="$HOME/.npm-global/bin:$PATH"
REPO="$(cd "$(dirname "$0")" && pwd)"
STATE="${OPENCLAW_STATE_DIR:-$HOME/.openclaw}"
TEST="${MRKIM_TEST:-}"           # 시험용: 서비스 설치를 건너뜀 (가짜 키와 함께 쓸 것)
WS="$STATE/workspace"
ENVF="$STATE/.env"
DONE="$STATE/.mrkim-restored"
step() { echo; echo "== $*"; }

if [ -z "$TEST" ] && [ "$(uname)" != "Linux" ]; then echo "이 스크립트는 WSL(Ubuntu) 안에서만 실행하세요."; exit 1; fi
if [ -z "$TEST" ]; then
  read -r -p "맥의 김비서를 껐나요? 켜져 있으면 답장이 두 번 옵니다. (y/N) " a
  [[ "$a" =~ ^[yY]$ ]] || { echo "맥에서 먼저 끄고 다시 실행하세요."; exit 1; }
fi

step "1/6 최신 백업 가져오기"
mkdir -p "$WS"
if [ -f "$DONE" ]; then
  echo "이미 복원한 컴퓨터라 메모는 덮어쓰지 않음"
else
  [ -n "$TEST" ] || git -C "$REPO" pull --ff-only
  rsync -a "$REPO/workspace/" "$WS/"
fi

step "2/6 비밀 키 저장"
if [ -s "$ENVF" ]; then
  echo "이미 저장돼 있음 (다시 넣으려면 $ENVF 를 지우고 실행)"
else
  ask() { local v=""; while [ -z "$v" ]; do read -r -s -p "$1 붙여넣고 엔터 (화면에 안 보임): " v; echo >&2; v="$(printf %s "$v" | tr -d '[:space:]')"; done; printf %s "$v"; }
  D="$(ask '디스코드 봇 토큰')"; N="$(ask 'NEIS 키')"; G="$(ask '구글 Gemini 키')"
  ( umask 077; printf 'DISCORD_BOT_TOKEN=%s\nNEIS_API_KEY=%s\nGEMINI_API_KEY=%s\n' "$D" "$N" "$G" > "$ENVF" )
  ( umask 077; printf %s "$N" > "$WS/tools/.neis_key" )
  unset D N G
  echo "저장함"
fi

step "3/6 OpenClaw 기본 설정"
if [ ! -f "$STATE/openclaw.json" ]; then
  openclaw onboard --non-interactive --accept-risk --mode local --auth-choice skip --skip-bootstrap \
    --skip-channels --skip-daemon --skip-health --skip-hooks --skip-search --skip-skills --skip-ui \
    --gateway-auth token --gateway-bind loopback --gateway-port "${MRKIM_PORT:-18789}" --workspace "$WS" >/dev/null
fi
if [ ! -f "$STATE/.mrkim-discord-plugin" ]; then
  if [ -n "$TEST" ]; then openclaw plugins install "$MRKIM_DISCORD_SRC" --force --accept-capabilities
  else echo "디스코드 플러그인 권한을 물으면 내용을 보고 허용하세요."; openclaw plugins install @openclaw/discord; fi
  touch "$STATE/.mrkim-discord-plugin"
fi
python3 - "$REPO/config/openclaw.json" "$STATE/openclaw.json" "$STATE" <<'PY'
import json, os, shutil, sys
src, dst, state = sys.argv[1:4]
old = json.loads(open(src).read().replace("/Users/jjoyeongjae/.openclaw/agents", state + "/agents"))
new = json.load(open(dst))
shutil.copy(dst, dst + ".before-restore")
for key in ("agents", "channels", "tools", "skills"):
    if key in old:
        new[key] = old[key]
new["agents"]["defaults"]["workspace"] = state + "/workspace"
new["agents"]["defaults"].pop("heartbeat", None)  # 2026.12부터 없어진 설정. 새 설치는 하트비트가 기본으로 꺼져 있음
new["agents"]["entries"]["main"]["workspace"] = state + "/workspace"
new.setdefault("plugins", {}).setdefault("entries", {}).update(old["plugins"]["entries"])
fd = os.open(dst + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w") as f:
    json.dump(new, f, ensure_ascii=False, indent=2)
os.replace(dst + ".tmp", dst)
PY
openclaw config validate

step "4/6 김비서 켜기"
if [ -z "$TEST" ]; then
  sudo loginctl enable-linger "$(whoami)"
  openclaw gateway install
  openclaw gateway restart || openclaw gateway start
fi
for i in $(seq 1 30); do
  openclaw cron list --all --json --timeout 5000 >/dev/null 2>&1 && break
  [ "$i" = 30 ] && { echo "Gateway가 안 켜졌어요. 'openclaw gateway status' 결과를 보내 주세요."; exit 1; }
  sleep 2
done
echo "켜짐"

step "5/6 자동 작업 등록"
python3 - "$REPO/config/automations.json" "$WS" <<'PY'
import glob, json, os, subprocess, sys
src, ws = sys.argv[1:3]
MAC = "/Users/jjoyeongjae/.openclaw/workspace"

def oc(*a):
    r = subprocess.run(["openclaw", *a], capture_output=True, text=True, timeout=90)
    if r.returncode:
        sys.exit(f"실패: openclaw {' '.join(a[:2])}: {(r.stderr or r.stdout)[-600:]}")
    return r.stdout

def jobs():
    out = oc("cron", "list", "--all", "--json")
    return {j["name"]: j["id"] for j in json.loads(out[out.index("{"):], strict=False)["jobs"]}

have = jobs()
mine = [j for j in json.load(open(src)) if not j.get("declarationKey")]
for j in mine:
    if j["name"] in have:
        print("이미 있음:", j["name"]); continue
    p, s, d = j["payload"], j["schedule"], j["delivery"]
    a = ["cron", "add", "--name", j["name"], "--cron", s["expr"], "--tz", s["tz"], "--exact", "--session", j["sessionTarget"]]
    if p["kind"] == "command":
        a += ["--command-argv", json.dumps([x.replace(MAC, ws) for x in p["argv"]]), "--command-cwd", ws,
              "--timeout-seconds", str(p["timeoutSeconds"])]
        if p.get("noOutputTimeoutSeconds"):
            a += ["--no-output-timeout-seconds", str(p["noOutputTimeoutSeconds"])]
    else:
        a += ["--message", p["message"].replace(MAC, ws)]
    if d.get("to"):
        a += ["--announce", "--channel", d["channel"], "--to", d["to"]]
    else:
        a += ["--no-deliver"]
    oc(*a)
    print("등록:", j["name"])
have = jobs()
n = 0
for f in glob.glob(os.path.join(ws, "tools", "*.py")):
    t = u = open(f).read()
    for j in mine:
        u = u.replace(j["id"], have[j["name"]])
    if u != t:
        open(f, "w").write(u); n += 1
print(f"스크립트 {n}개의 작업 번호를 새 것으로 바꿈")
PY
touch "$DONE"

step "6/6 확인"
openclaw cron list
if [ -z "$TEST" ]; then
  openclaw channels status || true
  python3 "$WS/tools/school.py" timetable tomorrow || true
fi
echo; echo "===== 끝 ====="
