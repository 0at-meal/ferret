from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

GUARD = Path(__file__).resolve().parents[2] / ".claude" / "hooks" / "guard_eval.py"


def run_guard(root: Path, payload: dict | None = None, *args: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(root)}
    data = json.dumps({**payload, "cwd": str(root)}) if payload is not None else ""
    return subprocess.run(
        [sys.executable, str(GUARD), *args], input=data, text=True, capture_output=True, env=env
    )


@pytest.fixture()
def project(tmp_path: Path) -> Path:
    (tmp_path / "eval").mkdir()
    (tmp_path / "eval" / "score.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "src").mkdir()
    return tmp_path


def test_not_frozen_allows_eval_edit(project: Path) -> None:
    payload = {"tool_name": "Edit", "tool_input": {"file_path": str(project / "eval" / "score.py")}}
    assert run_guard(project, payload).returncode == 0


# (tool_name, kind, value, expected); kind "abs" = file_path relative to the project root
# made absolute, "path" = file_path used verbatim, "cmd" = shell command.
CASES = [
    ("Edit", "abs", "eval/score.py", 2),
    ("Write", "path", "eval\\new.py", 2),
    ("Edit", "abs", "src/a.py", 0),
    ("Edit", "abs", "evaluation.py", 0),
    ("Bash", "cmd", "sed -i s/1/2/ eval/score.py", 2),
    ("Bash", "cmd", "echo hi > eval/x.txt", 2),
    ("PowerShell", "cmd", "Remove-Item eval\\score.py", 2),
    ("Bash", "cmd", "uv run python -m eval.run --split dev25 --system bm25_function", 0),
    ("Bash", "cmd", "cat eval/score.py && rm -rf build", 0),
    ("Bash", "cmd", "git checkout eval/score.py", 2),
    ("Edit", "abs", ".claude/settings.json", 2),
    ("Bash", "cmd", "uv run pytest -q eval/tests", 0),
    ("Bash", "cmd", "cat eval/score.py | tee eval/copy.py", 2),
]


@pytest.mark.parametrize(("tool", "kind", "value", "expected"), CASES)
def test_frozen_cases(project: Path, tool: str, kind: str, value: str, expected: int) -> None:
    assert run_guard(project, None, "--freeze").returncode == 0
    if kind == "abs":
        tool_input = {"file_path": str(project / value)}
    elif kind == "path":
        tool_input = {"file_path": value}
    else:
        tool_input = {"command": value}
    result = run_guard(project, {"tool_name": tool, "tool_input": tool_input})
    assert result.returncode == expected, result.stderr


def test_verify_detects_tamper(project: Path) -> None:
    assert run_guard(project, None, "--freeze").returncode == 0
    ok = run_guard(project, None, "--verify")
    assert ok.returncode == 0
    assert "frozen and intact" in ok.stdout
    (project / "eval" / "score.py").write_text("x = 2\n", encoding="utf-8")
    bad = run_guard(project, None, "--verify")
    assert bad.returncode == 1
    assert "EVAL TAMPERED: content changed eval/score.py" in bad.stderr


def test_freeze_refuses_twice(project: Path) -> None:
    assert run_guard(project, None, "--freeze").returncode == 0
    assert run_guard(project, None, "--freeze").returncode == 1
