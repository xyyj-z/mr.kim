# 김비서 (김준표 🎩) 백업

[OpenClaw](https://www.npmjs.com/package/openclaw)로 만든 개인 AI 비서 **김준표**의 성격·기억·일정·자동 작업 백업입니다.
"트릭 없이 깔끔하고 확실하게 문제를 풀어드리는 마술사 같은 비서" 컨셉으로, 디스코드에서 대화하고 정해진 시간에 알림을 보냅니다.

> ⚠️ 개인정보가 들어 있으니 이 저장소는 **반드시 Private**으로 유지하세요.

> 🤖 클로드에게 맡길 때는 [CLAUDE.md](CLAUDE.md)부터 읽게 하세요. 지금 상태, 규칙, 지금까지 있었던 일이 정리돼 있습니다.

---

## 김비서 구성

| 항목 | 내용 |
|---|---|
| 플랫폼 | OpenClaw `2026.12.18` (윈도우 WSL2 Ubuntu, 2026-12-23에 맥에서 옮김) |
| 모델 | `google/gemini-3.5-flash-lite` (Google 플러그인). 한도(429)에 걸리면 `gemini-3.1-flash-lite` → `gemini-3.5-flash` 로 자동 전환. 하트비트 없음, 대화 기록 200KB 넘으면 자동 요약 |
| 대화 채널 | Discord 봇 (허용된 사용자만 응답, 멘션 없이도 응답) |
| 주요 기능 | 아침 8시 브리핑(시간표·일정·D-day·NCS), **아침 8시 새 취업뉴스 전부(링크)**, 밤 10:10 자습실 알림(월~목, 공휴일 제외), **저녁 6시 고졸 채용 공고 알림**, 안 온 메시지 자동 재전송(delivery-guard) |
| Gateway | 로컬 전용 `127.0.0.1:18789`, systemd 서비스로 상시 실행 |

## 폴더 구조

```
workspace/              ← ~/.openclaw/workspace 를 그대로 복사한 것 (김비서의 본체)
  SOUL.md               성격·말투
  IDENTITY.md           이름, 컨셉, 이모지
  USER.md               사용자에 대한 고정 지시사항
  AGENTS.md             행동 규칙 (기억 관리, 금지사항, 단체방 매너, 자동화 원칙 등)
  MEMORY.md             오래 기억할 사실·결정
  DREAMS.md             기억 정리(dreaming) 기록
  memory/               날짜별 기억 노트, todo_state.json, dreaming/
  schedule.md           일정표 (아침 8시 알림이 여기서 오늘 일정을 읽음, [D-day] 표시는 디데이 계산)
  tools/dday.py         schedule.md 의 [D-day] 일정 남은 날짜 계산
  tools/school.py       NEIS 급식·시간표 조회 (NEIS_API_KEY 필요)
  tools/jobs.py         고졸 채용 공고 알리미 (잡알리오 공기업 + 금융권 뉴스, 키 필요 없음)
  tools/news.py         고용24 취업뉴스 새 기사 전부 링크 (키 필요 없음)
  tools/dorm_reminder.py 자습실 알림 (월~목, NEIS 학사일정의 공휴일·휴업일 제외)
  tools/coding.py      오늘 코테 (Python / SQL 하루씩 번갈아 5문제)
  tools/delivery_guard.py 자동 메시지 4개가 실제로 도착했는지 확인, 실패하면 다시 실행
  tools/delivery.py    뉴스·채용 공고 중 전송 실패한 항목을 다음에 다시 보내게 하는 도우미. 가져오기 실패는 memory/fetch_failed.json에 표시 (exit 1 하면 오류 원문이 디스코드에 올라가서)
  tools/discord_once.py 메시지를 한 번만 보내기 + 10분 안에 똑같이 여러 번 올라간 메시지 지우기
  tools/todo_autolog.py 새벽 4시에 전날 todo-log 자동 업로드 (이미 올렸으면 안 함)
  tools/todo_log.py    todo-log를 정해진 틀로 올리거나 이미 있는 로그를 고침 (김비서가 직접 쓰지 않고 이걸 실행). --repair: 틀이 다른 로그를 메모 파일 기준으로 자동 수정 (delivery-guard, 새벽 4시 작업이 실행)
config/
  openclaw.json         ~/.openclaw/openclaw.json 사본 (토큰 값은 <REDACTED>)
  env.example           ~/.openclaw/.env 의 키 이름만 (값은 비어 있음)
  automations.json      자동 작업(알림 등) 목록 — DB에 있던 것을 내보낸 것
backup.sh               이 백업을 만드는 스크립트
```

**백업에 없는 것** (일부러 뺌)
- `.env`, `tools/.neis_key`, gateway 토큰 — 비밀값
- `~/.openclaw/agents/` — 대화 세션 DB (기억은 `workspace/memory`, `MEMORY.md`에 따로 있음)
- `plugin-skills/` — OpenClaw 설치 시 자동으로 생기는 바로가기
- `tmp`, `cache`, `logs`, `media`

---

## 새 컴퓨터에서 복원하기

> **윈도우 WSL(Ubuntu)이면** 저장소를 `~/.openclaw-backup` 에 clone 한 뒤 `bash ~/.openclaw-backup/restore_wsl.sh` 하나로 아래 과정을 대신할 수 있습니다. 먼저 옛 컴퓨터의 김비서를 끄세요.

### 1. 준비물
- Node.js (LTS)
- 이 저장소에 접근 가능한 GitHub 계정
- 비밀값 2개 (백업에 없으므로 따로 챙길 것)
  - `DISCORD_BOT_TOKEN` — [Discord Developer Portal](https://discord.com/developers/applications) → 봇 → Bot → Reset Token
  - `NEIS_API_KEY` — [NEIS 교육정보 개방 포털](https://open.neis.go.kr) 마이페이지
  - Google(Gemini) 로그인/API 키 — 설치 마법사에서 다시 연결

### 2. OpenClaw 설치 & 기본 설정
```bash
npm install -g openclaw
openclaw onboard
```
마법사에서 Google 모델, Discord 채널, Gateway(로컬)를 설정합니다. 끝나면 `~/.openclaw/`가 생깁니다.

### 3. Gateway 잠시 끄기
```bash
openclaw daemon stop
```

### 4. 백업 받아서 덮어쓰기
```bash
git clone https://github.com/xyyj-z/mr.kim.git ~/.openclaw-backup
rsync -a ~/.openclaw-backup/workspace/ ~/.openclaw/workspace/
```

### 5. 비밀값 넣기
`~/.openclaw/.env` 를 만들고 `config/env.example` 의 키에 값을 채웁니다.
```
DISCORD_BOT_TOKEN=...
NEIS_API_KEY=...
```

### 6. 설정 맞추기
`config/openclaw.json` 을 참고해서 `~/.openclaw/openclaw.json` 을 맞춥니다. **파일을 통째로 덮어쓰지 말고** 아래 항목만 옮기세요 (gateway 토큰은 새 컴퓨터 것을 그대로 써야 함).
- `agents.defaults.model.primary`, `agents.entries.main.modelPolicy`
- `channels.discord` 전체 (허용 사용자 ID, 서버(guild) 설정, responsePrefix)
- `plugins.entries` (google, discord 활성화)
- `tools.profile`

경로에 `/Users/jjoyeongjae/...` 가 있으면 새 컴퓨터의 사용자 이름에 맞게 고치세요.

### 7. 자동 작업 다시 만들기
`config/automations.json` 을 보고 다시 등록합니다. `Heartbeat`, `Memory Dreaming Promotion` 처럼 `declarationKey` 가 있는 항목은 OpenClaw가 알아서 만드니 건너뛰고, 직접 만든 알림(예: 자습실 알림)만 등록하면 됩니다.
```bash
openclaw cron add --help     # 옵션 확인
```
가장 쉬운 방법은 Gateway를 켠 뒤 디스코드에서 김비서에게 "automations.json 에 있는 알림 다시 등록해 줘"라고 시키는 것입니다.

### 8. 실행 & 확인
```bash
openclaw daemon start
openclaw doctor
openclaw cron list
```
디스코드에서 말을 걸어 김비서가 예전처럼 답하면 완료.

### 9. (선택) 자동 백업 다시 켜기
새 컴퓨터에서도 매일 밤 11시 백업을 하려면 `backup.sh` 를 launchd에 등록합니다. 아래 "자동 백업" 참고.

---

## 자동 백업

**지금(윈도우 WSL)은 Ubuntu의 cron이 매일 23:00에 실행합니다.** `crontab -l` 로 확인할 수 있습니다. 그 시각에 꺼져 있거나 자고 있으면 그날은 건너뜁니다.

아래는 **맥에서 쓸 때**의 설명입니다.

- **언제:** 매일 23:00 (맥이 잠자기 중이었다면 깨어날 때 한 번 실행, 꺼져 있었다면 다음 날)
- **무엇을:** 바뀐 게 있을 때만 커밋 & push
- **어디서:** `~/.openclaw-backup/backup.sh` ← `~/Library/LaunchAgents/com.xyyj.mrkim-backup.plist`
- **로그:** `~/.openclaw-backup/backup.log`

```bash
# 지금 바로 백업
~/.openclaw-backup/backup.sh

# 자동 백업 끄기 / 켜기
launchctl bootout gui/$(id -u)/com.xyyj.mrkim-backup
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.xyyj.mrkim-backup.plist
```

launchd 설정 파일 내용 (새 컴퓨터에서 `~/Library/LaunchAgents/com.xyyj.mrkim-backup.plist` 로 저장, 경로의 사용자 이름은 바꿀 것):
```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.xyyj.mrkim-backup</string>
  <key>ProgramArguments</key>
  <array><string>/bin/bash</string><string>/Users/jjoyeongjae/.openclaw-backup/backup.sh</string></array>
  <key>StartCalendarInterval</key>
  <dict><key>Hour</key><integer>23</integer><key>Minute</key><integer>0</integer></dict>
  <key>StandardOutPath</key><string>/Users/jjoyeongjae/.openclaw-backup/backup.log</string>
  <key>StandardErrorPath</key><string>/Users/jjoyeongjae/.openclaw-backup/backup.log</string>
</dict>
</plist>
```
