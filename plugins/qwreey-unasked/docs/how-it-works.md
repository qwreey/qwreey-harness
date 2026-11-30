# qwreey-unasked 동작

## 왜 있나
메인이 서브에이전트가 혼자 정한 동작을 사용자에게 묻지도 알리지도 않고 합친 사고가 여러 번 있었다. 보고 글은 확인된 사실처럼 읽혀서, 그 안의 선택이 사용자의 결정이 아니라는 것을 메인이 놓친다. 이 플러그인은 그 선택이 적힌 줄을 메인에게 다시 보여 준다. 좁게 시작했다: 서브에이전트 끝에서만 보고, 모델은 부르지 않는다.

## 무엇을 찾나
표는 모두 `hooks/unasked.py` 맨 위에 있다.

- `SELF_PATTERNS`: 스스로 정했다는 말.
  - 영어는 주어가 `I` 인 것만: `I decided`, `I chose`, `I opted`, `I picked`, `I settled on`, `I went with`, `I assumed`, 그리고 `my call`, `judgment call`, `I made the call`.
  - 한국어는 주어를 흔히 빼므로 과거형 동사로: `정했`, `결정했`, `골랐`, `택했`, `선택했`, `임의로`, `제가 고른`/`내가 정한`, `기본값으로 했`, `가정했`.
- `OTHER_PATTERNS`: 다른 이가 정한 것을 옮기는 말(`the user decided`, `you chose`, `사용자가 ... 정했`, `같이 정한`). 줄에서 이 부분을 먼저 지우고 `SELF_PATTERNS` 를 본다. 그래서 "사용자가 이름을 정했다" 는 안 맞고, "사용자가 이름을 정했고 색은 임의로 골랐다" 는 맞는다.
- `SECTION_NAMES`: 이 제목(`Decided on my own`, `Decisions`, `Design decisions`, `임의로 정한 것` 등) 아래의 줄은 문구가 없어도 모두 알린다. 제목은 마크다운 제목, 굵은 글씨, 콜론으로 끝나는 줄 어느 꼴이든 된다. 절은 다음 제목이나, 빈 줄 뒤의 목록이 아닌 글에서 끝난다. 절에 `none`, `없음` 만 있으면 알릴 것이 없다.
- 보지 않는 것: 코드 블록(```` ``` ````), 인용 줄(`>`).
- `SKIP_TYPES`, `SKIP_DESC_PREFIXES`: 읽기와 검색만 하는 에이전트(`Explore`, `qwreey-advisor:reviewer`, `claude-code-guide`, `coderag:doc-locator`, `web-fetch`)와 설명이 `debate:` 로 시작하는 토론자. 그 보고는 원래 의견이라 고른 말이 곧 일의 내용이다.
- 서브에이전트가 띄운 에이전트(meta.json 의 `parentAgentId`, `spawnDepth` > 1)는 보고가 메인이 아니라 부모에게 가므로 건너뛴다. 부모는 자기 보고의 `Decided on my own` 에 옮겨 적는다.

## 어떻게 전하나
1. **SubagentStop**: `last_assistant_message` 와, `SubagentHandback` 으로 끝낸 에이전트면 그 transcript 끝의 호출 입력(`message`)을 본다. 맞은 줄을 `$TMPDIR/claude-unasked/<session_id>.json` 에 에이전트별 대기로 남긴다. 같은 보고(맞은 줄의 해시가 같음)는 다시 남기지 않고, 이어 받아 새 보고를 내면 다시 남긴다. SubagentStop 의 출력은 끝나던 서브에이전트에게만 가고 메인에게는 가지 않으므로 여기서는 아무것도 내지 않는다.
2. **메인의 PostToolBatch 또는 UserPromptSubmit**(입력에 `agent_id` 가 없을 때): 대기 중인 것을 모두 꺼내 한 `<harness-hook name="unasked" level="warn">` 태그로 내고 낸 것으로 표시한다. 메인이 일하는 중이면 보고가 다음 도구 결과와 함께 붙으므로 PostToolBatch 가, 쉬는 중이면 보고가 새 턴으로 들어오므로 UserPromptSubmit 이 낸다. 상태 파일이 없으면 바로 돌아간다(도구 묶음마다 도는 길).
3. 인용은 에이전트마다 8줄, 한 줄 200자까지. 넘으면 몇 줄, 몇 자를 뺐는지 적는다. 꺾쇠는 `&lt;` 로 풀어 인용이 우리 태그를 흉내 내지 못하게 하고, 이 세션의 nonce 는 지운다.
4. 상태는 3일 지나면 지운다. 어떤 실패든 아무것도 내지 않고 exit 0.

## 서브에이전트에 싣는 글
`context/subagent.md` 를 SubagentStart 에 싣는다(`ambient.py`, fork 는 부모 맥락을 물려받아 건너뛴다). 보고 끝에 `Decided on my own` 제목 아래 지시문에 없던 선택(동작, 기본값, 상수, 글귀, 이름)을 한 줄씩, 없으면 `none` 을 적게 한다. 이 제목이 위 `SECTION_NAMES` 에 있어 훅이 그 줄을 그대로 알린다. 메인 세션에는 싣지 않는다(`ambient.md` 없음).

## 끄기
- 알림: `HARNESS_UNASKED_NOTICE=off`(환경 변수, `.claude/harness.env`, 사용자 harness.env, 플러그인 옵션 `harness_unasked_notice`). 꺼져 있는 동안 나갈 차례였던 것은 낸 것으로 표시해, 다시 켰을 때 한꺼번에 나오지 않는다.
- 서브에이전트 글: `HARNESS_UNASKED_AMBIENT=off`(옵션 `harness_unasked_ambient`).
