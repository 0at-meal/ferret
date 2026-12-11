# ADR-0001: Python 3.11, uv, hatchling, src layout, name `ferret-loc`

Status: accepted (2026-11-28)

**Context.** REF-LAPTOP has Python 3.11.1 and uv 0.13.8. The PyPI names `ferret`,
`ferret-mcp`, `ferret-search` are taken; `ferret-loc` returned 404 (free) on 2026-11-17
[R:claims C6].

**Decision.** Distribution `ferret-loc`, import package `ferret_loc`, console script
`ferret-loc = "ferret_loc.cli:main"`. `src/` layout, build backend `hatchling==1.33.0`,
`requires-python = ">=3.11,<3.14"`, env + lock with `uv` (`uv.lock` committed). CLI via
stdlib `argparse` (no extra dependency).

**Rejected.** `ferret-mcp` (taken). Poetry / pip-tools (uv is already installed and faster).
Python 3.12+ only (would exclude REF-LAPTOP). typer/click (an extra dependency for 4
subcommands).

**Consequences.** numpy and networkx are pinned to their last 3.11-compatible releases
(ARCHITECTURE §2). PyPI cannot reserve names; the human registers a pending trusted publisher for `ferret-loc` at gate S7-00 (H7.2), and S7-03 publishes.
