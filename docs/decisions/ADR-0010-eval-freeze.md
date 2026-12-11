# ADR-0010: Freezing `eval/` with a sentinel + manifest + hooks

Status: accepted (2026-11-28)

**Decision.** After human approval (S1-12) the agent runs
`python .claude/hooks/guard_eval.py --freeze`, which writes `eval/FROZEN` (sha256 of every
file under `eval/`, CRLF-normalised). From then on:
- PreToolUse hook blocks Edit/Write/MultiEdit/NotebookEdit on `eval/**`,
  `.claude/settings.json`, `.claude/hooks/**`, and Bash/PowerShell commands that modify
  them (heuristic per command segment; tested by `tests/unit/test_guard_eval.py`);
- PostToolUse hook runs `guard_eval.py --verify` and the fast tests after every `.py` edit;
- CI runs `--verify`; a mismatch fails the build;
- `permissions.deny` blocks edits of `eval/FROZEN` itself.

**Rejected.** Read-only file attributes (agent can undo with one command, OS-specific);
a separate repo for eval (heavier for a solo project); deny rules alone (static, cannot
express "only after Stage 1"; do not cover `sed -i` / `rm`) [R:tooling].

**Consequences.** Hooks are a guard rail against accidents, not a security boundary
(a determined process can still write files). The manifest + CI check makes tampering
visible.
