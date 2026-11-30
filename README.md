# qwreey-harness

Claude Code 하네스(사용자 레벨 `~/.claude` 정본, `/q:doctor` 진단, 감사 에이전트 초안, 규약 합의안)를 관리하는 저장소다.
특정 언어나 sandbox 에 묶이지 않게 짰다. 언어별 검사는 **툴킷**(지금 luau, web 골격)에 둔다. 플러그인은 하나씩 골라 설치하고 설치본만으로 돈다. 설정은 각 플러그인의 `/config` 옵션(userConfig)이고, `home/.claude/harness.env` 는 저장소 층과 튜닝 값을 위한 고급용 선택 파일이다.

| 위치 | 무엇 |
|---|---|
| `home/.claude/` | `~/.claude` 관리 파일의 정본(settings.json, harness.env, lib/harness_env.py, statusline/. rules/ 는 luau-core 링크만 남고 나머지는 qwreey-conventions 플러그인의 `rules/`. 훅은 플러그인으로 옮겼다. 사용자 호출 스킬은 `q` 플러그인으로 옮겼다. 전역 CLAUDE.md 는 두지 않고, 상시 규약은 플러그인 주입(`plugins/<p>/context/`)이라 플러그인마다 끄고 켠다). 목록 `home/MANIFEST` |
| `tools/home-sync.sh` | 정본 ↔ 실제 `~/.claude` 동기화(status / diff / apply / pull / new-migration / env). settings.json 은 복사가 아니라 `home/settings-migrations/` 마이그레이션(`tools/settings-migrate.py`) |
| `plugins/q/` | 사람이 치는 명령 플러그인 `q`(`/q:` 만 치면 전부 나온다): `/q:start` 온보딩, `/q:doctor` 진단(코어 검사 + `skills/doctor/scripts/toolkits/<이름>.py`), `/q:away`·`/q:back` 자리 비움, 서브에이전트 고지·슬롯 훅(원장 `scripts/subagent_ledger.py`) 포함. 이름은 사용자명 qwreey 에서 왔다. 설명 `plugins/q/docs/` 상시 규약(훅 메시지 배경)은 q 의 SessionStart·SubagentStart·UserPromptSubmit(보충) 주입(`plugins/q/context/ambient.md`, `<plugin name="q">`)이 싣는다. q 를 끄면 같이 빠진다(끄기 `HARNESS_Q_AMBIENT=off`). |
| `plugins/qwreey-sessions/` | 세션 기록 자동화: session-log 훅(분리 프로세스 요약, 저장소 밖 보관), `/qwreey-sessions:checkpoint`·`import`·`recall`. README 카드 `plugins/qwreey-sessions/README.md` |
| `plugins/qwreey-workspace/` | 다른 저장소 읽기 전용 게이트(`workspace_gate.py`)와 `qwreey-workspace:workspace` 스킬(지도, 살아 있는 세션, worktree 잠금), 규약 주입. 카드 `plugins/qwreey-workspace/README.md` |
| `plugins/qwreey-advisor/` | 모델이 부르는 독립 검토(별도 플러그인). luau 지식은 `luau-kb` 플러그인 |
| `plugins/qwreey-conventions/` | 코드 주석·모델용 문서 관례(둘 다 rule, 기존 주석·문서 정리 명령 `comments-cleanup`·`docs-cleanup`)와 추가한 줄을 한 줄로 알리는 훅, 구조 한도(`structure-reminder`)·셸 우회 쓰기(`bash-bypass-reminder`)·auto memory 배치(`memory-placement`) 알림 훅. 옛 user-level 훅들을 대체 |
| `plugins/qwreey-voice/` | Claude 가 사용자에게 말하고 일을 넘기는 방법의 한국어 지침을 세션 시작에 싣는다(글 한 파일, 모든 플랫폼). 카드 `plugins/qwreey-voice/README.md` |
| `plugins/qwreey-unasked/` | 서브에이전트가 지시문에 없던 것을 혼자 정했다고 보고하면 그 줄을 메인 세션에 한 번 알리는 훅과, 보고 끝에 혼자 정한 것을 적게 하는 서브에이전트 글(모든 플랫폼). 카드 `plugins/qwreey-unasked/README.md` |
| `plugins/qwreey-reply-language/` | 답이 사용자 언어에서 영어로 새면 턴 끝에서 다시 쓰게 하는 훅(`reply-language`, 모든 플랫폼). 카드 `plugins/qwreey-reply-language/README.md` |
| `plugins/luau-lsp/` | `.luau` 에 luau-lsp 언어 서버를 붙이는 플러그인(진단, hover, 정의 찾기, Rojo 면 Roblox 정의 파일). 바이너리는 따로 설치하고 런처가 찾는다. luau-kb 팩은 LSP 를 싣지 않는다. 카드 `plugins/luau-lsp/README.md` |
| `plugins/qwreey-proc-guard/` | 무거운 실행(벤치·퍼저)이 choom 없이 나가면 거절하는 PreToolUse 훅(`heavy-proc-guard`, Linux 전용), 자기 셸에 걸리는 `pgrep -f` 대기 루프를 거절하는 훅(`self-match-guard`, 모든 플랫폼), Bash 명령 앞뒤의 디스크 여유 공간 경고와 명령이 남긴 core dump 정리 알림(`resource-guard`, core 는 Linux 만) |
| `plugins/qwreey-license/` | 라이선스 파일을 정본에서 받아 쓰고 대조하는 스킬 `qwreey-license:license`(고르기 주의점, GitHub API·SPDX 에서 받아 연도·소유자 채우기, LICENSE·manifest 대조, 서드파티 고지). 훅 없음. 카드 `plugins/qwreey-license/README.md` |
| `.claude/base/` | 목표와 구조(`overview.md`), 사용자가 정한 하네스 원칙(`harness-principles.md`), 저장소 사이 갈린 규약의 합의안(`decisions/`, D-xx) |
| `.claude/research/drafts/` | 설치 전 초안(감사 에이전트, 위임, coderag 분류 예시, 분리 계획). 결론이 자리 잡았거나(landed) 접은(rejected) 초안은 `.claude/archive/research/drafts/` 로 옮긴다 |
| `lib/` | 플러그인(과 coderag)이 함께 쓰는 코드·문구의 정본. 설치되지 않고, 플러그인은 사본을 든다. 정본을 고친 뒤 `tools/sync-copies.py --apply`. 설명 `lib/README.md` |
| `tools/sync-copies.py` | `@copy-of`(파일)·`@start-replace`/`@end-replace`(영역) 표시를 따라 사본을 정본에 맞춘다(기본 diff, `--apply`, `--check`) |
| `tools/usage-report.py` | 훅 비용과 쓰임 측정(읽기만): 세션 트랜스크립트에서 훅마다 횟수·수준·글자 수·실행 시간·거부, 상시 주입, 서브에이전트, 토큰을 Markdown(`--json`)으로. `--time-hooks` 는 도구 호출마다 도는 훅을 임시 샌드박스에서 돌려 시간을 잰다. 도움 모듈 `usage_scan.py`, `usage_bench.py` |
| `tools/tests/` | 저장소 전체 테스트. 모델이 보는 글의 스냅숏과 크기 래칫(`tools/regen-prompt-surface.py` 로 다시 만든다), 훅 판정 재생 묶음(`hook-replay/cases/*.json`). 설명 `tools/tests/README.md` |
| `intake/` | 외부 프로젝트 반입 자리(사본은 git 에서 제외). 절차 `intake/README.md` |
| `.claude/audit/` | 조사·감사 보고서. 반입 프로젝트 감사는 `.claude/audit/intake/` |
| `PLAN.md`, `HUMAN_TODO.md`, `.claude/handoff/` | 작업 계획, 사람이 할 일, 다른 세션 인계 |

## 플러그인만 설치하기

동료처럼 필요한 플러그인만 쓰는 경우. 클론, harness.env, `home-sync` 는 필요 없다.

1. 마켓을 한 번 더한다: `claude plugin marketplace add <GitHub 저장소>`.
2. `plugins/*/README.md` 카드를 보고 고른 것을 설치한다: `claude plugin install <이름>@qwreey-harness`. 설치본(`~/.claude/plugins/cache/` 의 사본)만으로 돈다.
3. 설정은 `/plugin configure <이름>@qwreey-harness` 나 `/config` 의 플러그인 옵션에서 고른다. 다른 저장소는 qwreey-workspace 가 세션 기록에서 자동으로 찾고, 빠진 곳은 그 옵션으로 더한다.
4. 갱신: 공식이 아닌 마켓은 자동 갱신이 기본으로 꺼져 있다. `/plugin` 의 Marketplaces 에서 자동 갱신을 켜거나, `claude plugin marketplace update qwreey-harness` 뒤 `claude plugin update <이름>@qwreey-harness`, 그다음 `/reload-plugins`.

## 하네스 전체를 sandbox 에 설치하기

이 저장소를 클론해 `~/.claude` 정본(`home/`)까지 쓰는 경우(저자). 로컬 폴더 마켓이라 플러그인이 저장소에서 바로 실린다.

전제: `git`, `python3`(3.11 이상, `tomllib`), `bash` 4 이상. `jq` 는 있으면 쓴다(없으면 플러그인 설치 보고만 빠진다). `choom`(util-linux)은 있으면 쓴다. Windows 는 아래 "Windows" 절.

1. **클론**한다. 위치는 상관없다(`home-sync` 와 마켓 경로는 클론 위치에서 정해진다).
   ```bash
   cd <작업공간>            # 예: ~/Projects
   git clone <qwreey-harness 저장소 URL> qwreey-harness
   ```
2. **환경 설정**(선택): 보통의 설정은 각 플러그인의 `/config` 옵션이다. `home/.claude/harness.env` 는 그 밖의 고급 값만 이 sandbox 에 맞게 고친다. 키 설명은 이 파일의 주석에 있다. 기본값은 여러 플러그인이 읽는 키면 `home/.claude/lib/harness_env.py` 의 `DEFAULTS`, 한 플러그인만 읽는 키면 그 플러그인의 `docs/how-it-works.md` 와 읽는 코드(`ENV_DEFAULTS` 등).
   - `HARNESS_TOOL_INSTALLS`: 툴체인 설치 경로(mise 기본은 `~/.local/share/mise/installs`)
   - `HARNESS_HEAVY_WRAP`: 무거운 실행 래퍼. 메모리를 다른 세션과 공유하지 않으면 빈 값으로 둔다(훅이 아무것도 막지 않는다). 키를 지우면 choom 이 있을 때만 쓴다
   - `HARNESS_AGENT_PUSH`: 에이전트 push 정책(normal / deny). 위임 uid 대역은 qwreey-delegate 의 `/config` 옵션이다
   - 파일을 커밋하고 싶지 않으면 다른 곳에 두고 `HARNESS_ENV=<경로>` 를 셸 환경에 둔다. 같은 이름의 환경 변수는 파일보다 우선한다.
   - 이 파일은 사용자 층이고, `/config` 옵션이 그 위에 온다. 저장소마다 다르게 하려면 그 저장소 `.claude/harness.env`(팀 공유, 커밋), 나만 쓰려면 `.claude/harness.local.env`(그 저장소 `.gitignore` 에 넣는다)에 같은 키를 둔다. 키마다 합치고 local > 저장소 공유 > `/config` 옵션 > 사용자 harness.env 순으로 이기며 환경 변수가 모두를 이긴다. 실행 경로·기기 고유값·보안 게이트 키는 저장소 층이 바꾸지 못한다(공용 키는 `home/.claude/lib/harness_env.py` 의 `USER_ONLY`, 플러그인 키는 그 플러그인의 `ENV_USER_ONLY` 등).
3. **확인**: `tools/home-sync.sh env` 로 푼 값을, `tools/home-sync.sh status` 로 링크 대상(MANIFEST 의 `link` 줄)이 있는지 본다.
   `~/.claude` 대신 다른 곳에 먼저 시험하려면 `CLAUDE_HOME=/tmp/test-home tools/home-sync.sh apply`.
4. **반영**: `tools/home-sync.sh diff` 로 검토한 뒤 `tools/home-sync.sh apply`. 기존 파일은 `*.bak-<시각>` 으로 남는다.
   - **settings.json 은 덮어쓰지 않는다.** 정본은 `home/settings-migrations/NNNN-<slug>.json`(연산: set/add/remove/delete/hook-upsert/hook-remove, 모두 멱등)이고,
     apply 는 아직 적용 안 한 것만 순서대로 **한 번씩** 적용해 id 를 `~/.claude/.home-sync-migrations` 에 기록한다. 마이그레이션에 없는 값(내가 `/plugin`·`/config` 로 만든 것)은 건드리지 않고,
     적용 뒤 내가 끈 값은 되돌리지 않는다. 실패하면 그 마이그레이션만 되돌린다. `diff` 는 연산별 변경/no-op 과 결과 diff, `new-migration <slug>` 는 빈 파일을 만든다.
     **적용된 마이그레이션은 고치지 않는다.** 한 번이라도 apply 한 id 는 다시 돌지 않으므로, 바꿀 것은 새 번호(0002, 0003 …)로 추가한다. 0001 은 첫 apply 전까지만 고칠 수 있다.
   - **플러그인:** 마이그레이션은 `extraKnownMarketplaces`·`enabledPlugins` 로 "무엇을 켤지" 만 선언한다(공식 배포 방식과 같음). 실제 설치는 Claude Code 가 세션을 시작할 때 한다(사용자 레벨 settings 에서도 확인, 2026-11-11: apply 뒤 새 세션에서 q·qwreey-advisor 이 손으로 설치하지 않았는데 설치되고 쓰였다). `status`/`apply` 끝에 설치 안 된 것과 설치 명령을 보여 준다. 바로 설치하려면 `HOME_SYNC_INSTALL_PLUGINS=1 tools/home-sync.sh apply`.
   - 훅은 플러그인(`q`, `qwreey-advisor`, `qwreey-conventions`, `qwreey-proc-guard`)이 등록하므로 settings.json 에 훅 명령이 없다(옛 user-level 훅 등록은 마이그레이션 0006 이 걷는다). 남는 것은 statusLine 의 `$HOME/.claude/statusline/harness-status.py` 뿐이라 `CLAUDE_CONFIG_DIR` 로 설정 디렉터리를 옮겼다면 그 경로만 고친다. 훅은 사용자 설정을 `$CLAUDE_CONFIG_DIR`(기본 `~/.claude`)에서 읽는다.
5. **luau 팩**(luau 툴킷): luau-kb 는 이 저장소의 도메인 팩(`packs/luau-kb`, 기본 꺼짐)이다. Luau 저장소의 `.claude/settings.json` 에 `"enabledPlugins": {"luau-kb@qwreey-harness": true}` 를 더한다(6번의 마켓 등록이 먼저). 예전 `~/.claude/skills/luau-*`·`~/.claude/rules/luau-core.md` 심볼릭 링크는 지운다(둘 다 두면 겹친다).
6. **q 플러그인**: `claude plugin marketplace add <qwreey-harness 폴더>` 후 `claude plugin install q@qwreey-harness`(마이그레이션 0002 가 켠다). 옛 `~/.claude/skills/{away,back,harness-doctor}` 는 apply 가 지우지 않는다: `tools/home-sync.sh status` 의 고아 보고를 보고 직접 정리한다.
7. **진단**: Claude Code 에서 `/q:doctor --user`, 그다음 `/q:doctor <저장소>`.
   스크립트만 돌리려면 `python3 -I <qwreey-harness>/plugins/q/skills/doctor/scripts/scan.py --env` 와 `... scan.py <저장소>`. 정본 검사(`home/` 대조, 설치 어긋남)는 이 저장소에서 연 세션에서만 돈다. 다른 곳에서 돌리려면 환경 변수 `HARNESS_DOCTOR_ROOT` 로 이 폴더를 알린다.

## Windows

Windows(회사 PC)에서도 플러그인과 `home-sync` 가 돌게 짰다. 실제 Windows 기기에서는 아직 확인하지 않았다(확인 순서는 `HUMAN_TODO.md` 의 "회사 Windows PC 첫 실행 확인").

**필요한 것**
- **Git for Windows**(Git Bash 포함). Claude Code 가 훅과 Bash 도구를 Git Bash 로 돌리고, `tools/home-sync.sh` 도 Git Bash 에서 돌린다. Git Bash 를 못 찾으면 settings 의 `env` 에 `CLAUDE_CODE_GIT_BASH_PATH`(`bash.exe` 경로)를 둔다.
- **Python 3.11 이상, `python3` 이라는 이름으로.** 훅 명령이 `python3 -I -X utf8 "..."` 이다.
  - python.org 의 Python install manager(지금 권장 설치 방법)나 Microsoft Store 판은 `python3` 를 준다.
  - 옛 python.org 설치 관리자(3.13 이하)는 `python`·`py` 만 준다. 설치 폴더(`python.exe` 가 있는 곳)에서 `python.exe` 를 `python3.exe` 로 복사한다.
  - `python3` 를 쳤을 때 Microsoft Store 가 열리면 그것은 Windows 의 앱 실행 별칭(가짜)이다. 설정 > 앱 > 고급 앱 설정 > 앱 실행 별칭에서 `python3.exe` 를 끈다.
  - 확인: Git Bash 에서 `python3 -c "import sys; print(sys.executable)"`. `/q:doctor --user` 도 `WIN-PYTHON3`, `WIN-GITBASH` 로 알린다.
- 프로젝트가 문서함, 바탕화면 등 어디에 있어도 된다. 다른 저장소는 세션 기록에서 자동으로 찾고, 빠진 곳은 qwreey-workspace 의 `/config` 옵션(`;` 구분, `C:/...` 경로)으로 더한다.
- 설치 순서는 위 "다른 sandbox 에 설치하기"와 같다. 명령은 모두 Git Bash 에서 친다. 마켓 경로는 `home-sync apply` 가 클론 위치로 채운다.

**되는 것**
- 플러그인 훅 전부(q, qwreey-sessions, qwreey-workspace, qwreey-conventions, qwreey-reply-language, qwreey-advisor, qwreey-operator, qwreey-unasked), statusline, `/q:away`·`/q:back`, session-log 요약 워커(파일 잠금은 `msvcrt`, 워커는 분리 프로세스로).
- `-X utf8` 로 한국어 Windows 의 코드 페이지(cp949)와 상관없이 UTF-8 로 읽고 쓴다.
- luau-lsp 플러그인은 `.cmd` 런처로 뜬다(카드 `plugins/luau-lsp/README.md` 의 Windows 절).

**안 되는 것**
- qwreey-delegate(agy·codex 위임): Linux 와 root 가 있어야 한다. Windows 에서는 실행을 거절한다.
- qwreey-proc-guard 의 무거운 실행 검사(`heavy-proc-guard`): Linux 의 `choom` 일이라 Windows 에서는 아무것도 막지 않는다. `self-match-guard` 와 `resource-guard` 의 디스크 경고는 돌고, core dump 알림은 Linux 만이다.
- `/q:doctor` 의 살아 있는 세션 검사: `/proc` 이 없어 건너뛴다(worktree 정리 전에는 직접 확인한다).
- luau-kb 의 벤치(`bench/run.sh`)와 스니펫 셸 스크립트는 `choom`·`prlimit` 을 쓰는 Linux 용이다.

## 새 언어·툴체인

`plugins/q/docs/doctor-toolkits.md` 의 "새 툴킷 추가하기"를 따른다.
coderag 의 지식 계층과 같은 구도다: 코어 = global, 툴킷 + `<툴킷>-kb` = pack, 대상 저장소 = project.
