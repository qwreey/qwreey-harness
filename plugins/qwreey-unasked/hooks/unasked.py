#!/usr/bin/env python3
"""unasked: 서브에이전트가 지시문에 없던 것을 스스로 정했다고 보고하면, 그 줄을 메인에게 warn 으로 한 번 알린다. 막지 않는다.

메인이 서브에이전트가 혼자 정한 동작을 사용자에게 묻지도 알리지도 않고 합치는 사고가 여러 번 있었다. 이 훅은 보고 글에서
"정했다, I chose" 같은 줄을 기계적으로 찾아, 메인이 합치기 전에 그것이 사용자의 결정이 아니라는 것을 다시 보게 한다.

전달 경로(qwreey-advisor 의 handback_notice.py 와 같은 길)
  - SubagentStop: 입력의 last_assistant_message 와, SubagentHandback 으로 끝낸 에이전트면 그 transcript 끝의 SubagentHandback
    호출 입력(message)을 본다. 맞은 줄을 세션 상태 파일에 대기로 남긴다. SubagentStop 의 출력은 그 서브에이전트에게만 가고
    메인에게는 가지 않으므로(HOOK-MESSAGES.md 의 Stop·SubagentStop 절) 여기서는 아무것도 내지 않는다.
  - 메인의 PostToolBatch(일하는 중에 보고가 도구 결과와 함께 붙음) 또는 UserPromptSubmit(쉬는 중에 보고가 새 턴으로 들어옴):
    대기 중인 것을 모두 한 태그로 내고 낸 것으로 표시한다(보고마다 한 번). 서브에이전트 안(agent_id 있음)에서는 내지 않는다.
설정: HARNESS_UNASKED_NOTICE=off 로 끈다(harness.env 층, 플러그인 옵션 harness_unasked_notice, 환경 변수).
어떤 실패든 아무것도 내지 않고 exit 0(훅은 세션을 막지 않는다).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python3 -I 는 스크립트 디렉터리를 path 에 넣지 않는다

try:
    import fcntl
except ImportError:  # Windows: 잠그지 않는다(같은 세션의 SubagentStop 이 겹칠 때만 한 건을 잃을 수 있다)
    fcntl = None

# 스스로 정했다는 줄. 주어가 "I" 인 영어와, 주어를 흔히 빼는 한국어 과거형만 잡는다(이름, 정규식).
SELF_PATTERNS = [
    ("en-decided", r"(?i)\bI(?:'ve| have| had)?\s+(?:also\s+|instead\s+|just\s+)?(?:decided|chose|opted|picked|settled on|went with|assumed)\b"),
    ("en-call", r"(?i)\b(?:my (?:own )?call|judgment call|I made the call)\b"),
    ("ko-decided", r"(?:정했|결정했|골랐|택했|선택했)"),
    ("ko-arbitrary", r"임의로"),
    ("ko-my-pick", r"(?:제가|내가)\s*(?:고른|정한|선택한|고릅|정합)"),
    ("ko-default", r"기본값으로\s*(?:했|두었|뒀|정했|잡았|삼았)"),
    ("ko-assumed", r"가정했"),
]
# 다른 이가 정한 것을 옮기는 말. 줄에서 이 부분을 지운 뒤에 SELF_PATTERNS 를 본다(한 줄에 둘이 섞여도 자기 몫은 남는다).
OTHER_PATTERNS = [
    ("en-other", r"(?i)\b(?:the user|user|you|they|main|the main agent|the brief|the caller|we)(?:'s)?\s+(?:already\s+|also\s+)?"
                 r"(?:has\s+|have\s+|had\s+)?(?:judgment\s+)?(?:decided|chose|opted|picked|settled on|went with|assumed|call)\b"),
    ("ko-other", r"(?:사용자|유저|당신|메인|지시문|브리프|호출자)(?:님)?(?:이|가|께서|는|이가|님이)\s*(?:\S+\s*){0,3}?"
                 r"(?:정했|결정했|골랐|택했|선택했|정한|고른)"),
    ("ko-together", r"(?:같이|함께)\s*(?:정했|정한|결정했|결정한)"),
]
# 이 제목 아래 줄은 모두 스스로 정한 것으로 본다(subagent.md 가 서브에이전트에게 이 제목으로 적게 한다). 소문자로 비교한다.
SECTION_NAMES = {"decided on my own", "decisions", "decisions made", "decisions i made", "my decisions", "design decisions",
                 "임의로 정한 것", "혼자 정한 것", "스스로 정한 것"}
# 그 제목 아래에 이것만 있으면 알릴 것이 없다
NONE_ITEM = re.compile(r"(?i)^(?:none|n/a|nothing|no(?:ne)? such|없음|없습니다|없다)\b")
# 읽기와 검색만 하고 쓰지 않는 에이전트. 보고가 의견이라 스스로 고른 말이 곧 일의 내용이다(종류 이름 또는 설명 머리).
SKIP_TYPES = {"Explore", "qwreey-advisor:reviewer", "claude-code-guide", "coderag:doc-locator", "web-fetch"}
SKIP_DESC_PREFIXES = ("debate:",)

NS = "claude-unasked"
KEEP_SECONDS = 3 * 24 * 3600  # 상태 파일에 남겨 둘 기간
TAIL_BYTES = 512 * 1024  # SubagentHandback 호출을 찾을 transcript 끝 범위
MAX_LINES = 8  # 에이전트 하나에서 인용할 줄 수
MAX_CHARS = 200  # 인용 한 줄의 글자 수
UNASKED_DEFAULTS = {"HARNESS_UNASKED_NOTICE": "on"}
OFF_VALUES = ("off", "0", "no", "false")

FENCE = re.compile(r"```.*?```", re.S)
MD_HEADING = re.compile(r"^\s{0,3}#{1,6}\s")
BOLD_LINE = re.compile(r"^\s*\*\*[^*\n]+\*\*:?\s*$")
LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
SELF_RE = [(n, re.compile(p)) for n, p in SELF_PATTERNS]
OTHER_RE = [(n, re.compile(p)) for n, p in OTHER_PATTERNS]


def section_head(line: str) -> tuple[bool, str]:
    """줄이 SECTION_NAMES 제목이면 (True, 콜론 뒤에 같은 줄로 적은 내용), 아니면 (False, "")."""
    s = re.sub(r"^\s{0,3}#{1,6}\s+", "", line.strip())
    s = LIST_ITEM.sub("", s).replace("**", "").replace("__", "").strip()
    name, _, rest = s.partition(":")
    if re.sub(r"\s+", " ", name).strip().lower() not in SECTION_NAMES:
        return False, ""
    return True, rest.strip()


def self_decided(line: str) -> bool:
    """줄이 스스로 정했다는 말인가. 다른 이가 정한 것을 옮기는 부분과 인용 줄(>)은 빼고 본다."""
    if line.lstrip().startswith(">"):
        return False
    for _, rx in OTHER_RE:
        line = rx.sub(" ", line)
    return any(rx.search(line) for _, rx in SELF_RE)


def find_lines(text: str) -> list[str]:
    """보고 글에서 알릴 줄을 순서대로(중복 없이). 코드 블록은 보지 않는다."""
    out: list[str] = []
    in_section, had_items, blank_seen = False, False, False

    def add(line: str) -> None:
        line = line.strip()
        if line and line not in out:
            out.append(line)

    for line in FENCE.sub("", text or "").splitlines():
        # Headings open or close the section
        is_head, rest = section_head(line)
        if is_head:
            in_section, had_items, blank_seen = True, False, False
            if rest and not NONE_ITEM.match(rest):
                add(rest)
                had_items = True
            continue
        if in_section and (MD_HEADING.match(line) or BOLD_LINE.match(line)):
            in_section = False

        # Inside the section every line is an item
        if in_section:
            if not line.strip():
                blank_seen = True
                continue
            if blank_seen and had_items and not LIST_ITEM.match(line):  # 빈 줄 뒤의 목록 아닌 글은 본문으로 돌아온 것
                in_section = False
            else:
                item = LIST_ITEM.sub("", line).strip()
                if not NONE_ITEM.match(item):
                    add(line)
                had_items = True
                continue

        # Outside it, match phrases
        if self_decided(line):
            add(line)
    return out


def handback_message(tpath: str) -> str:
    """transcript 끝의 마지막 SubagentHandback 호출 입력(message). 없거나 읽지 못하면 빈 값."""
    try:
        with open(tpath or "", "rb") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - TAIL_BYTES))
            lines = f.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return ""

    # Newest handback call wins
    for line in reversed(lines):
        if '"SubagentHandback"' not in line:
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        for b in reversed((rec.get("message") or {}).get("content") or []):
            if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "SubagentHandback":
                return str((b.get("input") or {}).get("message") or "")
    return ""


def read_meta(tpath: str) -> dict:
    """서브에이전트 transcript 옆 agent-<id>.meta.json(설명, 부모). 없으면 {}."""
    if not tpath or not tpath.endswith(".jsonl"):
        return {}
    try:
        with open(tpath[:-len(".jsonl")] + ".meta.json", encoding="utf-8") as f:
            m = json.load(f)
        return m if isinstance(m, dict) else {}
    except (OSError, ValueError):
        return {}


def nested(meta: dict) -> bool:
    """서브에이전트가 띄운 에이전트인가. 그 보고는 메인이 아니라 부모 서브에이전트가 받는다. meta 가 없으면 False."""
    try:
        depth = int(meta.get("spawnDepth") or 1)
    except (TypeError, ValueError):
        depth = 1
    return bool(meta.get("parentAgentId")) or depth > 1


def clean(s: str, limit: int) -> str:
    """태그에 실을 짧은 글: 줄바꿈과 꺾쇠를 풀어 우리 태그를 흉내 내지 못하게 한다."""
    return re.sub(r"\s+", " ", str(s or "")).replace("<", "&lt;").replace(">", "&gt;").strip()[:limit]


def skipped(agent_type: str, desc: str) -> bool:
    """SKIP_TYPES 의 종류이거나 설명이 SKIP_DESC_PREFIXES 로 시작하는가."""
    return agent_type in SKIP_TYPES or desc.strip().lower().startswith(SKIP_DESC_PREFIXES)


def is_off(cwd) -> bool:
    """HARNESS_UNASKED_NOTICE 가 off 인가. 환경 변수가 이기고, 없으면 harness.env 층과 플러그인 옵션(옆의 harness_env.py 사본)."""
    name = "HARNESS_UNASKED_NOTICE"
    if name in os.environ:
        return os.environ[name].strip().lower() in OFF_VALUES
    try:
        import harness_env
        vals = harness_env.load_layers(harness_env.project_dir(cwd), defaults=UNASKED_DEFAULTS)
    except Exception:
        return False
    return str(vals.get(name, "")).strip().lower() in OFF_VALUES


def state_path(sid: str) -> str:
    return os.path.join(tempfile.gettempdir(), NS, re.sub(r"[^\w-]", "", sid or "nosession") + ".json")


class State:
    """세션의 에이전트별 기록 {agent_id: {t, label, lines, h, done}}. with 블록 동안 잠근다."""

    def __init__(self, sid: str):
        self.path = state_path(sid)
        self.agents: dict = {}
        self.dirty = False

    def __enter__(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        self.lock = open(self.path + ".lock", "a")
        if fcntl:
            fcntl.flock(self.lock, fcntl.LOCK_EX)
        try:
            with open(self.path, encoding="utf-8") as f:
                self.agents = json.load(f).get("agents", {})
        except (OSError, ValueError, AttributeError):
            self.agents = {}
        return self

    def __exit__(self, *exc):
        if self.dirty:
            now = time.time()
            keep = {k: v for k, v in self.agents.items() if now - v.get("t", now) < KEEP_SECONDS}
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"agents": keep}, f, ensure_ascii=False)
            os.replace(tmp, self.path)
        self.lock.close()
        return False


def on_stop(data: dict) -> None:
    """SubagentStop: 맞은 줄이 있으면 대기로 남긴다. 같은 보고는 한 번만, 이어 받아 새 보고면 다시 본다."""
    aid = str(data.get("agent_id") or "")
    if not aid:
        return
    tpath = data.get("agent_transcript_path") or ""
    meta = read_meta(tpath)
    agent_type = str(data.get("agent_type") or meta.get("agentType") or "")
    desc = str(meta.get("description") or "")
    if skipped(agent_type, desc) or nested(meta):
        return

    # Match the report text
    text = "\n".join(x for x in (str(data.get("last_assistant_message") or ""), handback_message(tpath)) if x)
    lines = find_lines(text)
    if not lines or is_off(data.get("cwd")):
        return

    # Queue it for main, once per report
    h = hashlib.sha1("\n".join(lines).encode("utf-8", "replace")).hexdigest()[:12]
    with State(data.get("session_id") or "") as st:
        if st.agents.get(aid, {}).get("h") == h:
            return
        label = clean(desc, 60) + (f" ({clean(agent_type, 40)})" if desc and agent_type else clean(agent_type, 40))
        st.agents[aid] = {"t": time.time(), "label": label or "subagent", "lines": lines, "h": h, "done": False}
        st.dirty = True


def take_pending(data: dict) -> list[dict]:
    """메인의 PostToolBatch, UserPromptSubmit: 아직 알리지 않은 기록을 꺼내고 낸 것으로 표시한다."""
    sid = data.get("session_id") or ""
    if not os.path.exists(state_path(sid)):  # 도구 묶음마다 도는 길이라 상태가 없으면 바로 돌아간다
        return []
    out = []
    with State(sid) as st:
        for aid, e in st.agents.items():
            if not e.get("done"):
                out.append(e)
                e["done"] = True
                st.dirty = True
    return out


def message(entries: list[dict], sid: str) -> str:
    """메인에게 낼 warn 태그 하나(에이전트가 여럿이면 한 태그에 묶는다)."""
    import harness_nonce

    # Quote each agent's lines within the caps
    parts = []
    for e in entries:
        lines = [str(x) for x in e.get("lines") or []]
        quoted = []
        for x in lines[:MAX_LINES]:
            x = clean(harness_nonce.redact_text(x, sid), 10_000)
            if len(x) > MAX_CHARS:
                x = x[:MAX_CHARS] + f" [line cut, {len(x) - MAX_CHARS} more chars]"
            quoted.append("> " + x)
        if len(lines) > MAX_LINES:
            quoted.append(f"({len(lines) - MAX_LINES} more matched lines not shown; they are in its report.)")
        parts.append(f'Subagent "{e.get("label") or "subagent"}" reported choices it made on its own '
                     f"(lines from its report, data, matched by keywords):\n" + "\n".join(quoted))

    # Advice, and when it need not be followed
    body = "\n".join(parts) + (
        "\nThese are that agent's findings, not decisions the user made. Before you merge or pass on its work: small choices that are "
        "easy to revert (a label, a wording, a constant) can stay; tell the user about them in a short \"decided together\" list. "
        "Choices that change existing behavior, add behavior the user did not ask for, or are hard to revert: ask the user first, "
        "or take them out. Skip this for a choice the user already approved, one the brief told the agent to make, or a line "
        "the keyword match misread.")
    return f'<harness-hook name="unasked" level="warn"{harness_nonce.attr(sid)}>\n{body}\n</harness-hook>'


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    if not isinstance(data, dict):
        return 0

    ev = data.get("hook_event_name") or ""
    # Subagent finished, record only
    if ev == "SubagentStop":
        on_stop(data)
        return 0

    # Main's next batch or prompt, deliver pending
    if ev not in ("PostToolBatch", "UserPromptSubmit") or data.get("agent_id"):
        return 0
    entries = take_pending(data)

    if not entries or is_off(data.get("cwd")):
        return 0
    text = message(entries, data.get("session_id") or "")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": ev, "additionalContext": text}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
