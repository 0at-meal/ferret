#!/usr/bin/env python3
"""PostToolUse hook: after an Edit/Write to a Python file, check the eval freeze
and run the fast test suite. Standard library only.

Exit 0 = fine (or nothing to do). Exit 2 = failure; stderr is fed back to the agent.

Fast suite = `uv run pytest -q -x tests/unit eval/tests` (only the directories that
exist). It must stay under 60 seconds: no network, no datasets, no model downloads.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

TIMEOUT_SECONDS = 150
TAIL_LINES = 40
FAST_TEST_DIRS = ("tests/unit", "eval/tests")


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    tool_input = payload.get("tool_input") or {}
    file_path = str(tool_input.get("file_path") or "")
    if not file_path.endswith(".py"):
        return 0
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[2])
    if not (root / "pyproject.toml").exists():
        return 0  # Stage 0 has not created the project yet.

    guard = root / ".claude" / "hooks" / "guard_eval.py"
    verify = subprocess.run(
        [sys.executable, str(guard), "--verify"], cwd=root, capture_output=True, text=True
    )
    if verify.returncode != 0:
        print(verify.stderr.strip(), file=sys.stderr)
        return 2

    targets = [d for d in FAST_TEST_DIRS if (root / d).is_dir()]
    if not targets:
        return 0
    cmd = ["uv", "run", "pytest", "-q", "-x", "--no-header", *targets]
    try:
        proc = subprocess.run(
            cmd,
            cwd=root,
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
            shell=(os.name == "nt"),
        )
    except subprocess.TimeoutExpired:
        print(
            f"Fast tests exceeded {TIMEOUT_SECONDS}s. A unit test is too slow: move it to "
            "tests/integration and mark it @pytest.mark.integration.",
            file=sys.stderr,
        )
        return 2
    except FileNotFoundError:
        print("post_edit_tests: 'uv' not found on PATH; skipping tests.", file=sys.stderr)
        return 0
    if proc.returncode in (0, 5):  # 5 = no tests collected
        return 0
    tail = "\n".join((proc.stdout + "\n" + proc.stderr).strip().splitlines()[-TAIL_LINES:])
    print(
        f"Fast tests FAILED after editing {file_path}. Fix the code (not the test) before "
        f"doing anything else.\n$ {' '.join(cmd)}\n{tail}",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
