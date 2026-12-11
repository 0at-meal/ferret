#!/usr/bin/env python3
"""Freeze guard for eval/ (Claude Code hook + CLI). Standard library only.

Modes
-----
(no args)   PreToolUse hook. Reads the hook JSON payload on stdin. Once the
            sentinel file eval/FROZEN exists, blocks (exit code 2) any Edit /
            Write / MultiEdit / NotebookEdit whose target is a protected path,
            and any Bash / PowerShell command that would modify one.
--freeze    Create eval/FROZEN containing a sha256 manifest of every file under
            eval/. Refuses if eval/FROZEN already exists. Run once, in task
            S1-12, after the human approves the freeze.
--verify    Recompute the manifest and compare it with eval/FROZEN.
            Exit 0 = not frozen yet, or frozen and intact. Exit 1 = tampered.

Protected paths (only while eval/FROZEN exists):
    eval/**   .claude/settings.json   .claude/hooks/**

Exit codes in hook mode: 0 = allow, 2 = block (stderr is shown to the agent).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path

SENTINEL = "eval/FROZEN"
PROTECTED_DIRS = ("eval", ".claude/hooks")
PROTECTED_FILES = (".claude/settings.json",)
SKIP_DIR_NAMES = {"__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache"}
FILE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
SHELL_TOOLS = {"Bash", "PowerShell"}

# Commands that change files. If one of these appears in a shell command that
# also names a protected path, the command is blocked.
MUTATORS = re.compile(
    r"(?i)(?:^|[\s;|&(])(?:"
    r"rm|rmdir|mv|cp|touch|truncate|chmod|chown|ln|dd|install|patch|del|erase|ren|rd|move|copy|"
    r"sed\s+(?:-\w*\s+)*-\w*i\w*|perl\s+-\w*i\w*|"
    r"remove-item|ri|set-content|add-content|clear-content|out-file|move-item|copy-item|"
    r"new-item|rename-item|"
    r"git\s+(?:checkout|restore|reset|apply|am|rm|mv|stash|clean|revert|merge|rebase|cherry-pick)"
    r")(?=$|[\s;|&)])"
)
REDIRECT_TARGET = re.compile(r"(?:\d?>>?|\btee\s+(?:-a\s+)?)\s*([^\s;|&<>()]+)")
TOKEN_SPLIT = re.compile(r"[\s\"'`;|&<>()=,]+")
MSYS_DRIVE = re.compile(r"^/([a-zA-Z])/(.*)$")

BLOCK_MESSAGE = (
    "BLOCKED by .claude/hooks/guard_eval.py: '{target}' is frozen (eval/FROZEN exists).\n"
    "eval/, .claude/settings.json and .claude/hooks/ must not be modified after Stage 1.\n"
    "Reading eval/ is allowed (Read tool, cat, Get-Content) and so is running it\n"
    "(uv run python -m eval.run ...). If a harmless command was blocked, split it so the\n"
    "part that names eval/ contains no file-changing command.\n"
    "Do NOT try another tool or command to change it. If you believe the frozen code has\n"
    "a bug, append an entry under 'Open decisions' in human_in_loop.md describing it,\n"
    "then continue with the current task without changing the frozen files."
)


def project_root(payload: dict | None = None) -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(_from_msys(env)).resolve()
    # This file lives at <root>/.claude/hooks/guard_eval.py
    return Path(__file__).resolve().parents[2]


def _from_msys(raw: str) -> str:
    """Turn a Git Bash path like /d/ferret/x into D:/ferret/x on Windows."""
    if os.name == "nt":
        m = MSYS_DRIVE.match(raw)
        if m:
            return f"{m.group(1).upper()}:/{m.group(2)}"
    return raw


def _resolve(raw: str, base: Path) -> Path | None:
    raw = raw.strip().strip("\"'")
    if not raw:
        return None
    raw = _from_msys(raw.replace("\\", "/"))
    try:
        p = Path(raw)
        if not p.is_absolute():
            p = base / p
        return Path(os.path.normpath(str(p)))
    except (OSError, ValueError):
        return None


def is_protected(raw: str, root: Path, base: Path) -> bool:
    p = _resolve(raw, base)
    if p is None:
        return False
    try:
        rel = Path(os.path.normcase(str(p))).relative_to(os.path.normcase(str(root)))
    except ValueError:
        return False
    rel_posix = rel.as_posix()
    for d in PROTECTED_DIRS:
        d_norm = os.path.normcase(d).replace("\\", "/")
        if rel_posix == d_norm or rel_posix.startswith(d_norm + "/"):
            return True
    return any(rel_posix == os.path.normcase(f).replace("\\", "/") for f in PROTECTED_FILES)


SEGMENT_SPLIT = re.compile(r"&&|\|\||[;\n|]")


def check_shell(command: str, root: Path, base: Path) -> str | None:
    """Return the offending path if the command would modify a protected path.

    Each segment between ; && || | or newline is checked on its own, so
    `cat eval/x.py && rm -rf build` is allowed while `rm eval/x.py` is not.
    """
    for m in REDIRECT_TARGET.finditer(command):
        if is_protected(m.group(1), root, base):
            return m.group(1)
    for segment in SEGMENT_SPLIT.split(command):
        if not MUTATORS.search(segment):
            continue
        for token in TOKEN_SPLIT.split(segment):
            if token and is_protected(token, root, base):
                return token
    return None


def hook_main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        print("guard_eval: could not parse hook payload; allowing.", file=sys.stderr)
        return 0
    root = project_root(payload)
    if not (root / SENTINEL).exists():
        return 0
    tool = payload.get("tool_name", "")
    tool_input = payload.get("tool_input") or {}
    base = Path(_from_msys(payload.get("cwd") or str(root)))
    target: str | None = None
    if tool in FILE_TOOLS:
        raw = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
        if raw and is_protected(raw, root, base):
            target = raw
    elif tool in SHELL_TOOLS:
        target = check_shell(str(tool_input.get("command") or ""), root, base)
    if target is not None:
        print(BLOCK_MESSAGE.format(target=target), file=sys.stderr)
        return 2
    return 0


def manifest(root: Path) -> list[str]:
    """One line per file under eval/: '<sha256>  <posix path relative to root>'.

    CRLF is normalised to LF before hashing so the manifest is identical on
    Windows, Linux and macOS.
    """
    lines = []
    eval_dir = root / "eval"
    for path in sorted(eval_dir.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIR_NAMES for part in path.parts):
            continue
        rel = path.relative_to(root).as_posix()
        if rel == SENTINEL or path.suffix == ".pyc":
            continue
        digest = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        lines.append(f"{digest}  {rel}")
    return lines


def freeze_main() -> int:
    root = project_root()
    sentinel = root / SENTINEL
    if sentinel.exists():
        print("eval/FROZEN already exists; refusing to overwrite.", file=sys.stderr)
        return 1
    lines = manifest(root)
    if not lines:
        print("eval/ has no files; nothing to freeze.", file=sys.stderr)
        return 1
    sentinel.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"FROZEN: {len(lines)} files recorded in eval/FROZEN")
    return 0


def verify_main() -> int:
    root = project_root()
    sentinel = root / SENTINEL
    if not sentinel.exists():
        print("eval/ is not frozen yet (eval/FROZEN missing): OK")
        return 0
    recorded = [ln for ln in sentinel.read_text(encoding="utf-8").splitlines() if ln.strip()]
    current = manifest(root)
    if recorded == current:
        print(f"eval/ frozen and intact: {len(current)} files OK")
        return 0
    rec = {ln.split("  ", 1)[1]: ln.split("  ", 1)[0] for ln in recorded}
    cur = {ln.split("  ", 1)[1]: ln.split("  ", 1)[0] for ln in current}
    for name in sorted(set(rec) | set(cur)):
        if name not in cur:
            print(f"EVAL TAMPERED: missing {name}", file=sys.stderr)
        elif name not in rec:
            print(f"EVAL TAMPERED: unexpected new file {name}", file=sys.stderr)
        elif rec[name] != cur[name]:
            print(f"EVAL TAMPERED: content changed {name}", file=sys.stderr)
    print("Restore the frozen files with: git checkout <freeze-commit> -- eval/", file=sys.stderr)
    return 1


if __name__ == "__main__":
    if "--freeze" in sys.argv[1:]:
        sys.exit(freeze_main())
    if "--verify" in sys.argv[1:]:
        sys.exit(verify_main())
    sys.exit(hook_main())
