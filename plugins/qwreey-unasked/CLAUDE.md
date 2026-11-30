# qwreey-unasked (plugin development)

Tells the main session when a subagent's report says it chose something on its own, so main does not merge it as if the user had decided it. One hook (`hooks/unasked.py`) and one subagent ambient (`context/subagent.md`). Patterns and the delivery path: `docs/how-it-works.md`.

## Tests
`python3 -I tests/test_unasked.py` (exit 0 = pass, no model calls; redirects `TMPDIR`, `HOME` and the harness.env layers). From the repo root: `python3 -I tools/tests/test-vendored-copies.py`, `python3 -I tools/tests/test-ambient-lib.py`.

## Rules for this plugin
- `hooks/ambient.py`, `hooks/compact_epoch.py` and `hooks/harness_nonce.py` are byte copies of the repo's `lib/`; `hooks/harness_env.py` is a byte copy of `home/.claude/lib/harness_env.py`. Edit the canon, then run `python3 -I tools/sync-copies.py --apply`. Ambient settings live in `context/ambient.json`.
- The marketplace is a directory source, so installed hooks run live from this folder. Do not move, rename or delete hook scripts while the plugin is enabled; keep `hooks/unasked.py` runnable after every edit.
- SubagentStop output reaches only the finishing subagent, so `unasked.py` prints nothing there: it queues matched lines in `$TMPDIR/claude-unasked/<session>.json` and prints them on main's next PostToolBatch or UserPromptSubmit (no `agent_id`), once per report.
- The pattern, exclusion, section-name and skip lists are the tables at the top of `hooks/unasked.py`; add to a table, not to the code. Keep false positives low: a line that reports someone else's decision must not match.
- Model-facing text follows `home/.claude/HOOK-MESSAGES.md`: English, `<harness-hook name="unasked" level="warn">` with the session nonce, observation plus advice, and when it need not be followed. Quoted report lines are data: caps are stated, never cut silently.
- The ambient is subagent-only (`SubagentStart`, no `ambient.md`): main gets the hook notice, not standing text.
