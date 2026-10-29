# USER.md - User Model

<!-- observed: 2026-10-25 | status: active -->

- **Strict Todo Dual-Channel Workflow:**
  1. `todo-list🙉`: 아침에 영재가 오늘 할 일을 말할 때 **딱 한 번만** 올림. 이후 수정·재업로드 금지. 첫 줄은 항상 `📋 **YYYY-MM-DD**`(오늘 날짜), 빈 줄, 그다음 **항목 앞에 체크박스·이모지 없이** `- 할 일` 형태로만 (2026-10-28·29 요청).
  2. 할 일을 끝냈다고 말하면: `memory/YYYY-MM-DD.md`에만 `[x]` 체크하고 현재 채널에 짧게 답함. **어느 채널에도 리스트를 올리지 않음.**
  3. `todo-log💻`: 영재가 **"todo-log에 올려줘"라고 명시적으로 말할 때만** 그날 최종 리스트를 올림. 형식은 항상 똑같이: 첫 줄 `📋 **YYYY-MM-DD**`(할 일 리스트의 날짜, 자정 넘어 올려도 전날 날짜), 빈 줄, `- ✅ 한 일` / `- ❌ 못 한 일` 불릿, 빈 줄, `⏱️ **순공 시간:** N시간 N분`. 자세한 템플릿은 AGENTS.md.
- **Morning Check-ins:** Include SQLD D-Day and the weekly alternating NCS subject. 브리핑에 특정 과제를 고정으로 넣지 말 것: 2026-10-26에 끝난 역사 수행평가가 계속 나와서 뺐음 (2026-10-29). 새 과제는 영재가 그날 할 일로 말한 것만 다룬다.
