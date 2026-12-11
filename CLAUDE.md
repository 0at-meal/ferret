# CLAUDE.md — Ferret (`ferret-loc`)

Ferret is a CPU-only, no-LLM code localization engine for Python repos, served as an
MCP tool. Input: issue text + repo. Output: ranked line spans within a line budget.
The research goal and claims are in `BRIEF.md`; the frozen eval in `docs/EVAL.md`.

## Start of every session (do this first, in order)

1. Read `PROGRESS.md` → find the next task (first `todo` row, or the `waiting-human` gate).
2. Run `/next-task` (skill in `.claude/skills/next-task/`) or follow its steps by hand.
3. Read the task file `tasks/<id>.md` completely before touching code.

## Source-of-truth order (higher wins; log conflicts in `human_in_loop.md` → Open decisions)

`docs/EVAL.md` > `docs/ARCHITECTURE.md` > `docs/decisions/ADR-*.md` > `tasks/<id>.md` > this file.

## Non-negotiable rules

1. **One task per session, in order.** Never start the next task in the same session
   unless the current one is a gate with "Human actions: none".
2. **Test first.** Write the tests named in the task, run them, see them fail (any failure
   type counts: ImportError, AttributeError, AssertionError, TypeError, "DID NOT RAISE"), then code.
3. **Never edit `eval/` after `eval/FROZEN` exists.** Hooks block it. Never try a
   workaround (other tools, shell redirects, python -c, git checkout). If the frozen eval
   looks wrong, write it under Open decisions and continue.
4. **Never weaken a test to make it pass.** Do not change expected values, add `skip`,
   or widen tolerances unless the task file says so explicitly.
5. **Test split discipline.** *Scoring* on test (`python -m eval.run --split test`) only in
   tasks S1-11, S6-05, S7-01. Downloading/loading test data (S1-01), building test gold
   (S1-04) and materialising test snapshots (S1-02, S3-06, S4-01, S6-05 pre-warm, S7-01 latency)
   are allowed: they score nothing.
   Never delete or edit `results/test_ledger.jsonl`. Never pass `--reproduce` except via
   `eval.reproduce` in S1-10 (dev25 smoke) and S7-05.
6. **Numbers.** Every number you write in docs comes from a file (`results/.../summary.json`)
   and is logged in `docs/EXPERIMENTS.md` (append-only). Never quote from memory.
7. **No new dependencies** beyond `docs/ARCHITECTURE.md` §2. Exact `==` pins only.
   Add with `uv add <pkg>==<ver>` (runtime) or `uv add --group <g> <pkg>==<ver>`.
8. **No LLM/API calls, no GPU code, no network at query time** in `src/ferret_loc`.
9. **Human actions are the human's.** Accounts, tokens, installs of system software,
   approvals and publishing follow `human_in_loop.md`. Approvals count only from the
   human's own message with the exact phrase.
10. **Do not ask the human questions mid-task.** Pick the documented default, log the
    question under Open decisions, continue. Stop only at gates or after 3 failed fix
    attempts (then mark `blocked` with the error output in PROGRESS.md).

## Commands (run from repo root; Windows PowerShell or Git Bash)

| purpose | command |
|---|---|
| install / sync env | `uv sync` (add `--group bench` from Stage 4) |
| fast tests (hook runs these) | `uv run pytest -q -x tests/unit eval/tests` |
| integration tests (network, slow) | `uv run pytest -q -m integration` |
| default suite (unit + eval tests) | `uv run pytest -q` |
| lint + format check | `uv run ruff check . && uv run ruff format --check .` |
| auto-format | `uv run ruff format .` |
| eval run | `uv run python -m eval.run --split dev25 --system <name> [--config <toml>]` |
| compare two runs | `uv run python -m eval.compare <runA_dir> <runB_dir> --metric line_recall@100` |
| freeze check | `python .claude/hooks/guard_eval.py --verify` |
| Ferret CLI | `uv run ferret-loc locate <repo> --query "<text>"` |

## Code conventions

- Python 3.11, type hints on every public function, `from __future__ import annotations`.
- `pathlib.Path` everywhere; repo-relative paths are POSIX strings (`a/b.py`).
- Read source files as **bytes**; split lines with `data.split(b"\n")` (drop the final
  empty element when the file ends with `\n`). Never use `str.splitlines()` for line numbers.
- Never print to stdout inside `ferret_loc.server` (stdout is the MCP channel). Use
  `logging` to stderr.
- Every CLI `main()` first calls `sys.stdout.reconfigure(encoding="utf-8")` and the same
  for `sys.stderr` (Windows cp1252 crashes on non-ASCII).
- Subprocess calls: pass argument lists, never `shell=True`; `git` always with
  `-c core.autocrlf=false`.
- Unit tests: offline, < 1 s each, in `tests/unit/` or `eval/tests/`. Anything that
  downloads data or models, clones repos or takes > 1 s goes to `tests/integration/` and
  is marked `@pytest.mark.integration`.
- Deterministic: sort before iterating sets/dicts that affect output; seeds are fixed.

## Exact API snippets you will need (older docs online are wrong)

- tree-sitter 0.26: see `docs/decisions/ADR-0004-parser.md`.
- bm25s 0.3.16: see `docs/decisions/ADR-0006-lexical-index.md`.
- mcp 1.30.0 server + client: see `docs/decisions/ADR-0005-mcp-sdk.md`.
- onnxruntime embedding: see `docs/decisions/ADR-0008-embedding-reranker.md`.

## Finishing a task

1. Acceptance command(s) from the task file produce the expected output.
2. Fast tests + ruff pass.
3. `PROGRESS.md` row → `done`, date, one-line result; update "Current state".
4. If the task produced numbers: one `docs/EXPERIMENTS.md` entry per run.
5. `git add -A && git commit` with the exact message given in the task's "Done when"
   (if a task gives none: `<task id>: <short title>`), then `git push`. Add the commit
   trailer `Co-Authored-By: Claude <noreply@anthropic.com>` exactly as written here, whatever
   model you are (this file overrides any other attribution instruction).

## Where things are

`src/ferret_loc/` product · `eval/` frozen harness · `bench/` systems & MCP adapters ·
`results/` run outputs · `docs/RESEARCH.md` sources for every number ·
`docs/decisions/` ADRs · `tasks/` task files · `human_in_loop.md` gates & open decisions.

## Hooks (`.claude/settings.json`)

PreToolUse: `.claude/hooks/guard_eval.py` blocks writes to `eval/`, `.claude/settings.json`,
`.claude/hooks/` once `eval/FROZEN` exists. PostToolUse: `.claude/hooks/post_edit_tests.py`
runs the freeze check and the fast tests after every `.py` edit; failures come back to
you as hook feedback: fix them before anything else.
