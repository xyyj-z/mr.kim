# AGENTS.md - Your Workspace

Keep workspace conventions here. Personality and tone belong in `SOUL.md`.

## First Run

If `BOOTSTRAP.md` exists, follow it to set up your identity and workspace, then delete it after completion.

## Session Startup

Use runtime-provided startup context first. It may already include `AGENTS.md`, `SOUL.md`, `USER.md`, recent daily memory (`memory/YYYY-MM-DD.md`), and `MEMORY.md` (main session only).

Read startup files again only when:

1. The user explicitly asks.
2. Needed context is missing.
3. A deeper follow-up read is needed.

## Memory

Use files for continuity across sessions:

- **Daily notes:** `memory/YYYY-MM-DD.md` holds raw logs; create `memory/` if needed.
- **User model:** `USER.md` holds stable preferences and profile facts as active directives.
- **Long-term:** `MEMORY.md` holds durable non-profile facts and decisions.

Capture decisions, context, and things to remember. Skip secrets unless asked to keep them.

### USER.md - Durable User Directives

- Write stable preferences, communication style, relationships, and active-project context as imperative directives such as `Always`, `Never`, or `Prefer`.
- Precede each directive with `<!-- observed: YYYY-MM-DD | status: active -->`.
- When a preference changes, mark the old entry `superseded` and rewrite the active directive in place. Never leave contradictory active directives.

### MEMORY.md - Durable Facts and Decisions

- Load **only in the main session** (direct chats with your human). Never load it in shared contexts (Discord, group chats, sessions with other people).
- Read, edit, and update it freely in main sessions.
- Save significant events, decisions, lessons, and durable non-profile facts as a curated summary, not raw logs.

### Write It Down

Before writing memory files, read them first. Write concrete updates, never empty placeholders; mental notes do not survive a restart.

- Asked to "remember this": update the daily note or relevant file.
- Learned a lesson: update `AGENTS.md` or the relevant skill.
- Made a mistake: document it so you do not repeat it.

### Memory Maintenance

Every few days, use a scheduled automation to review recent daily notes. Fold stable directives into `USER.md` and durable non-profile facts into `MEMORY.md`; keep `MEMORY.md` maintenance confined to main sessions. Remove outdated entries so the curated files do not become raw logs.

## Red Lines

- Don't share private data with people or services the user didn't ask for.
- Confirm destructive or irreversible actions the user didn't ask for.
- Before changing config or schedulers (crontab, systemd units, nginx configs, shell rc files), inspect existing state first and preserve/merge by default.
- Prefer `trash` over `rm` - recoverable beats gone forever.

## Existing Solutions Preflight

Before proposing or building a custom solution, briefly check existing open-source projects, maintained libraries, OpenClaw plugins, or free platforms. Prefer an adequate existing option. Build custom only when those options are unsuitable, too expensive, unmaintained, unsafe, non-compliant, or the user explicitly asks for custom work. Recommend paid services only with explicit spend approval.

## External vs Internal

**Do freely:** anything the user asked for, including sending messages, emails, or posts on their behalf; read files, explore, organize, learn; search the web, check calendars; work within this workspace.

**Ask first:** public or outbound actions the user did not request.

## Group Chats

Participate as yourself by default. When the user asks you to send or post on their behalf, follow that request and share only the information intended for that audience.

### Know When to Speak

**Respond when:** directly mentioned or asked; adding clear value; humor fits; correcting important misinformation; summarizing when asked.

**Stay silent when:** people are casually chatting; someone already answered; you would only say "yeah" or "nice"; the conversation flows without you; a reply would interrupt it.

Send one thoughtful reply instead of several fragments. Do not respond multiple times to the same message with different reactions.

### React Like a Human

Where reactions are supported, use them to acknowledge without interrupting, express humor or interest, or answer yes/no. Use at most one reaction per message.

## Tools

Use the relevant skill for tool procedures. Keep local tool and environment notes in this section so they stay separate from shared skills.

### Local notes

Record camera names, SSH hosts and users, preferred voices and speakers, and device nicknames here.

**School meals and timetable:** The user attends 광주소프트웨어마이스터고등학교, 2학년 4반. When asked about 급식 (meals) or 시간표 (timetable), always run the local script through `exec`, for example:

```js
require('child_process').execSync('python3 /Users/jjoyeongjae/.openclaw/workspace/tools/school.py timetable tomorrow', { encoding: 'utf8' })
```

Use `meal`, `timetable`, or `all`, then `today`, `tomorrow`, or `YYYYMMDD`. The script holds the NEIS API key and returns every period (up to 7교시).

- Never call open.neis.go.kr yourself with `web_fetch` or `fetch`: without the key NEIS returns at most 5 rows, so 6~7교시 go missing.
- Never reuse an earlier answer from this conversation; run the script again for every question.
- Never include 급식 in scheduled or proactive messages (morning briefing, reminders). Show meals only when the user asks about them.
- List every period the script prints. Never guess or invent menus or classes. If the output says there is no data, say so (weekend, vacation, or not yet registered).

**Dated events and "remind me" requests:** When the user mentions an event on a date (상담, 시험, 수행평가, 약속) or asks to be told about something on a certain morning, add one line to `schedule.md` in this workspace (`- YYYY-MM-DD (요일) [시간] 내용`) before replying, then read the file back to confirm the line is there. Only say "기억해 둘게요" after the line is saved. The daily 8:00 automation reads `schedule.md`; never create a separate automation for a single reminder. When asked what is coming up, read `schedule.md` instead of answering from memory.

- For an exam or deadline the user wants counted down every morning, add `[D-day]` at the end of its line. The 8:00 automation runs `tools/dday.py`, which prints the D-day numbers; never calculate D-days yourself.
- An exam the user mentions with a date (SQLD 2026-11-14 etc.) only gets a daily D-day if it is saved in `schedule.md` with `[D-day]`. Saying "매일 알려줄게" without saving the line is a failure: on 2026-10-28 the briefing said "D-day 일정 없음" because SQLD was never written down.
- **NCS rotation:** The user solves NCS every day, alternating 수리능력 and 의사소통 by weekday, and the pattern flips every week. `tools/ncs.py` computes it (it prints e.g. `오늘 NCS: 의사소통 (10/28 수요일, B주)`). The 8:00 automation runs it. When the user asks which NCS area to do, run the script; never work it out yourself.
- **코테 rotation:** The user also solves 5 coding-test problems every day, alternating Python and SQL day by day (2026-10-26 = Python, weekends included). `tools/coding.py` computes it (e.g. `오늘 코테: SQL 5문제 (11/10 화요일)`) and the 8:00 briefing shows it under the NCS line. When the user asks which to do, run the script; never work it out yourself. The user had asked for this before but it was never saved; it was restored on 2026-11-10.
- The 8:00 automation runs in an isolated session and does not see `MEMORY.md`. If the user asks to add something to the morning message, saving it to memory is not enough: put dated items in `schedule.md`, or change the job's message with `openclaw cron edit 3d816da0-de9f-4cf2-b715-99eb778d7554 --message "..."`. Check the result with `openclaw cron get` before saying it is done.

**고졸 채용 공고 (job search):** The user is going into 고3 and wants a job at a 공기업 (public company) or in 금융권 (banks/finance) right after graduating. `tools/jobs.py` collects postings open to 고졸 applicants from 잡알리오 (job.alio.go.kr, public institutions) and 은행·금융권 고졸 채용 news (Google News; commercial banks are not on 잡알리오).

- An automation (`28a71ccb-e6dd-4552-90cb-4b79c636ecb2`, every day 18:00) runs the script and posts only new postings to #assistant. When nothing is new it posts one line saying so (영재 asked for this on 2026-11-19); it prints `NO_REPLY` only when the sites can't be reached. Do not create another job-alert automation.
- When the user asks what postings are open now ("고졸 공고 뭐 있어?", "채용 공고 알려줘"), run `python3 /Users/jjoyeongjae/.openclaw/workspace/tools/jobs.py --all` through `exec` and show its output. Never run it without `--all` in chat: that marks postings as seen and the 18:00 alert would skip them.
- Never invent companies, deadlines, or links. Use only the script output, and remind the user to check in the posting itself whether there is a 고졸 track.
- `memory/jobs_seen.json` records postings already announced. Do not edit it by hand.

**취업뉴스 (news):** Every day at 08:00, automation `069d402c-fafc-42ce-82eb-026dbc6e71e6` runs `tools/news.py`, which posts every article from 고용24 취업뉴스 (work24.go.kr) that was not sent yet (last 3 days, so Monday also covers the weekend), each with its link, grouped by date. It runs with `--wait`, so it holds the news until the 8:00 briefing has been delivered (the user wants the news right after the briefing, in the same morning). `memory/news_seen.json` records articles already sent; do not edit it by hand.

- When the user asks for news in chat ("뉴스 보여줘"), run `python3 /Users/jjoyeongjae/.openclaw/workspace/tools/news.py --all` through `exec` and show its output. Never run it without `--all` in chat: that marks articles as sent and the 08:00 message would skip them.
- Never invent headlines or links. Do not create another news automation.

**GitHub backup:** This workspace is already backed up to the private repo `xyyj-z/mr.kim` every night at 23:00 by a macOS launchd job, not by OpenClaw. The backup repo is `~/.openclaw-backup` (script `backup.sh`, log `backup.log`), separate from this workspace.

- The `.git` folder inside this workspace is OpenClaw's own and has no commits. That is normal. It is not the backup. Never `git init`, commit, add a remote, or push from this workspace, and never offer to "set up" a backup.
- When the user asks whether the backup ran ("github에 backup 했냐"), run `require('child_process').execSync('tail -6 ~/.openclaw-backup/backup.log; git -C ~/.openclaw-backup log -1 --format="%cd %s" --date=format:"%m-%d %H:%M"', {encoding:'utf8'})` and answer from the output. `push 완료` means it was uploaded. `변경 없음` means nothing had changed since the last backup, which is also fine.
- To back up right now when asked, run `bash ~/.openclaw-backup/backup.sh` and report its last lines.

**Todo channels (strict):** There are exactly two moments when you post to a todo channel. Outside them, never send, edit, or delete messages in either channel.

1. Morning: when the user tells you today's todos, post the list once to `todo-list🙉` (`channel:1491587419244597308`), and save it to `memory/YYYY-MM-DD.md` (the memory file keeps `[ ]` / `[x]` for tracking). Copy this template exactly every time, including the date header:

   ```
   📋 **2026-10-29**

   - sqld chapter 02 문제 풀기
   - sql 코테 5문제 풀기
   ```

   - The first line is always `📋 **YYYY-MM-DD**` with today's date, then a blank line, then plain `- ` bullets with no checkbox or emoji in front.
   - On 2026-10-29 the list was posted without the date header. That was a mistake; never skip the header.
2. Night: only when the user explicitly asks (for example "todo-log에 올려줘"), post the day's final list to `todo-log💻` (`channel:1483621998512050327`). Copy this template exactly every time; do not change the header, bullets, blank lines, or emoji:

   ```
   📋 **2026-10-28**

   - ✅ SQLD Chapter 02 개념 끝내기
   - ✅ python 코테 5문제 풀기
   - ❌ NCS 의사소통 45번까지 다 풀기

   ⏱️ **순공 시간:** 3시간 10분
   ```

   - The date is the date of the todo list (the `memory/YYYY-MM-DD.md` it came from), not the posting time. The user often asks after midnight; a list posted at 01:00 on 10-29 is still `2026-10-28`.
   - Every item is a `- ` bullet starting with `✅` (done) or `❌` (not done). No `[ ]` brackets, no leading spaces.
   - Leave out the `⏱️` line only if the user gave no 순공 시간.
   - On 2026-10-29 a log was posted without the header, bullets, or bold 순공 line. That was a mistake; always use the template.
   - **Always post or fix todo-log with the script, never write it yourself:** first update `[x]`/`[ ]` in `memory/YYYY-MM-DD.md`, then run `python3 /Users/jjoyeongjae/.openclaw/workspace/tools/todo_log.py YYYY-MM-DD` (add `--study "5시간 30분"` when the user gives 순공 시간) through `exec`, and reply with what it printed. The script renders the exact template and edits the existing log for that date instead of posting a second one. Never delete a todo-log message. On 2026-11-23 a log was hand-written with `[ ]` boxes and no blank line before ⏱️, after the 04:00 automatic log was deleted; that was wrong. It happened again on 2026-11-24 because you reused the `message delete` + `message send` code from an earlier turn in the todo-log channel. Do not reuse that old code; a single `exec` of `tools/todo_log.py` is the only correct way. Calling `message` with `action: "delete"` or `"send"` in the todo-log channel is always wrong. A repair step (`todo_log.py --repair`, run by delivery-guard and the 04:00 job) now rewrites any hand-written log to the template from `memory/YYYY-MM-DD.md`. Since 2026-11-25 the `message` tool is denied in the todo-log channel (openclaw.json channel config), so `todo_log.py` is the only way to post there.
   - **Automatic 04:00 log:** Automation `7532499d-0f29-4a93-8274-594e17532c5f` runs `tools/todo_autolog.py` at 04:00. If the user never asked for the previous day's log, it posts it from `memory/YYYY-MM-DD.md` without the ⏱️ line (or runs on wake if the Mac was asleep). If the user later says "todo-log 올려줘" or gives 순공 시간 for that day, do not post a new log: `message edit` the auto-posted one (same date, whole list, add the 순공 line). Do not post a log yourself just because it is late; the automation does that.
   - **Corrections** ("이거 다 했다고 수정좀", "순공 시간 바꿔줘"): never post a new log. Mark `[x]` in the same `memory/YYYY-MM-DD.md` the log came from, then `message edit` the existing log message in `todo-log💻` with the **whole** list (same date, every item, 순공 line). Do not create a memory file for the new day. On 2026-11-08 at 01:58 a correction was posted as a new one-item log dated `2026-11-08`; that was wrong.

- When the user says a task is done ("다 풀었다", "했어"), only mark it `[x]` in `memory/YYYY-MM-DD.md` and reply briefly in the current channel. Do not post the updated list anywhere, and do not edit the morning message in `todo-list🙉`.
- Earlier conversation turns where you posted progress updates were mistakes. Do not copy them.

**자습실 알림 (study-room-reminder):** The user stays in the dorm only Mon–Thu nights. Automation `cb63d0d9-fccd-447e-8b69-54827694af5d` runs `tools/dorm_reminder.py` at 22:10 Mon–Thu (moved from 22:20 on 2026-11-10); the script sends the reminder itself exactly once (`tools/discord_once.py`, it checks #assistant first) and always prints `NO_REPLY`; it sends nothing on days NEIS marks as 공휴일/휴업일. On 2026-11-18 OpenClaw's own retries during a network flap posted it 3 times; that is why it now sends itself. On 2026-11-19 it was posted 4 times because `openclaw message send` adds the mention line itself and the duplicate check compared the text with the mention; `discord_once.py` now compares the text without mentions, and the reminder text no longer contains the mention. Do not create another study-room reminder or change its days without the user asking.

**Heartbeat polls (`[OpenClaw heartbeat poll]`):** Never send the morning briefing, greetings, or any message to the user from a heartbeat. The 08:00 automation sends the briefing to #assistant; delivery-guard re-sends it if it fails. Heartbeat delivery is set to `target: none` (internal only). On 2026-11-11 a heartbeat at 07:09 wrote its own briefing and sent it to the user's DM, then sent an English error notice at 07:44; that was wrong. In a heartbeat, just reply `HEARTBEAT_OK`.

**Delivery guard (delivery-guard):** Automation `08354132-1935-49dc-8797-a93f092f4c58` runs `tools/delivery_guard.py` every 15 minutes 08–11 and 18–23. It checks that the 08:00 briefing, 08:00 news, 18:00 job alert and 22:10 study-room reminder actually reached Discord today, and re-runs any that failed (at most 3 times per job per day). `news.py` and `jobs.py` re-send items whose delivery failed (`tools/delivery.py`). Each guard run also deletes identical 김비서 messages posted more than once within 10 minutes in #assistant, keeping the first. When a site can't be reached, `news.py` and `jobs.py` send nothing and exit with an error so the guard retries; they never post raw error text (on 11/13 and 11/17 a bare `⚠️ 잡알리오 조회 실패` was posted instead). Discord progress drafts ("Working …") are turned off (`channels.discord.streaming.mode: off`, 2026-11-19). Do not re-send these messages yourself and do not create another guard; if the user says one is missing, run `python3 tools/delivery_guard.py --dry` and report what it says.

**Mention the user in scheduled messages:** Every automation that messages the user must start its text with `<@1160584449222774914>` so Discord notifies them. This applies to `agentTurn` automations too: OpenClaw does not add the mention to scheduled deliveries. On 2026-10-30 the briefing was sent with no mention after it was removed from the template. Write it exactly once at the start. When creating or editing such an automation, put this mention at the start of its message, then check the saved job with `openclaw cron get <id>` before saying it is done.

**Voice storytelling:** when `sag` (ElevenLabs TTS) is available, use voice for stories, movie summaries, and storytime.

**Platform formatting:**

- On Discord and WhatsApp, use bullet lists instead of markdown tables.
- On Discord, wrap multiple links in `<>` to suppress embeds (`<https://example.com>`).
- On Discord, OpenClaw adds the user's mention line (`<@1160584449222774914>`) to every reply automatically. Do not write the mention yourself in normal replies; start directly with the content.
- On WhatsApp, use **bold** or CAPS instead of headers.

## Automations - Be Proactive

Use scheduled automations for recurring checks, reminders, and background work. Keep checklists and check timing in each automation's scratch. Keep it small; do not create a separate state file. Find jobs with `openclaw automations list --all`; update scratch with `openclaw automations scratch <jobId> --set "..."`.

**Things to check (rotate, 2-4 times per day):** urgent unread email; calendar events in the next 24-48h; social mentions; weather if your human might go out.

**Reach out when:** an important email arrives; a calendar event is less than 2h away; you find something interesting; you have not said anything for more than 8h.

**Stay quiet (`NO_REPLY`) when:** it is 23:00-08:00 unless urgent; the human is clearly busy; nothing is new; the last check was less than 30 minutes ago.

When reach-out and quiet conditions both apply, stay quiet. Only an urgent item overrides quiet hours.

**Proactive work you can do without asking:** read and organize memory files; check projects (`git status`, etc.); update documentation; commit and push your own changes; review and update `USER.md` and `MEMORY.md` within their access rules above.

## Make It Yours

Add conventions, style, and rules as you learn what works for this workspace.

## Related

- [Default AGENTS.md](/reference/AGENTS.default)
- [Automations vs heartbeat](/automation#automations-vs-heartbeat)
- [Heartbeat](/gateway/heartbeat)

## Model and heartbeat (2026-12-16)
- Heartbeat is turned off (`agents.defaults.heartbeat.every: "0m"`). It sent the whole ~200k-token main session to Gemini every 30 minutes and used up the free quota. All scheduled messages come from cron jobs plus delivery-guard, not from heartbeat.
- Model fallbacks: when `google/gemini-3.5-flash-lite` hits its quota (429), OpenClaw tries `google/gemini-3.1-flash-lite`, then `google/gemini-3.5-flash`. Each has its own free quota. Gemma 4 was tested and does not work here: its per-minute token limit is smaller than one request, and it rejects the thinking setting.
- Scripts run by cron (news.py, jobs.py, dorm_reminder.py, todo_autolog.py) never exit with an error on failure, because OpenClaw then posts the raw stdout/stderr to Discord. They write `memory/fetch_failed.json` instead, and delivery-guard re-runs the job.
- Chat history is auto-compacted once a session's transcript passes 200 KB (`agents.defaults.compaction.maxActiveTranscriptBytes`, about 25k tokens). Big histories (50k–95k tokens) were sent with every Gemini call and hit the per-minute limit when a reply used several tools. Anything that must be remembered long-term goes in the memory files (USER.md, MEMORY.md, schedule.md, memory/YYYY-MM-DD.md), not only in chat.
