from __future__ import annotations

import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest

from eval.data import Instance
from eval.gold import Gold, Group
from eval.run import (
    RunContext,
    TestBudgetError,
    append_ledger,
    check_ledger,
    normalize_spans,
    ranked_functions,
    run,
    run_instance,
)
from eval.systems import PredSpan

A_PY = (
    b"def f():\n"
    + b"".join(b"    x%d = 1\n" % i for i in range(2, 11))
    + b"def g():\n"
    + b"".join(b"    y%d = 2\n" % i for i in range(12, 21))
)


def _gold(instance_id: str = "o__n-1") -> Gold:
    return Gold(
        instance_id=instance_id,
        repo="o/n",
        base_commit="0" * 40,
        files=("pkg/a.py",),
        lines={"pkg/a.py": (12,)},
        groups=(Group("pkg/a.py", "modify", (12,)),),
        functions=("pkg/a.py::g",),
        excluded_files=(),
    )


def _inst(instance_id: str = "o__n-1") -> Instance:
    return Instance(instance_id, "o/n", "0" * 40, "", "issue text")


def _make_repo(root: Path) -> Path:
    (root / "pkg").mkdir(parents=True, exist_ok=True)
    (root / "pkg" / "a.py").write_bytes(A_PY)
    return root


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    return _make_repo(tmp_path / "snap")


def _snapshot_fn(repo_dir: Path):
    @contextmanager
    def fn(inst: Instance) -> Iterator[tuple[Path, list[str]]]:
        yield repo_dir, []

    return fn


class FakeSystem:
    name = "fake"

    def __init__(
        self, spans: list[PredSpan] | None = None, exc: Exception | None = None, sleep: float = 0
    ) -> None:
        self.spans = spans or []
        self.exc = exc
        self.sleep = sleep
        self.locate_calls = 0

    def prepare(self, repo_dir: Path) -> None:
        return None

    def locate(self, query: str, budget_lines: int) -> list[PredSpan]:
        self.locate_calls += 1
        if self.sleep:
            time.sleep(self.sleep)
        if self.exc is not None:
            raise self.exc
        return list(self.spans)

    def close(self) -> None:
        return None


def test_normalize_strips_abs_prefix_and_backslashes(repo: Path) -> None:
    raw = [
        PredSpan(str(repo / "pkg" / "a.py"), 1, 2),
        PredSpan("pkg\\a.py", 3, 4),
        PredSpan("./pkg/a.py", 5, 6),
    ]
    assert [s.path for s in normalize_spans(raw, repo)] == ["pkg/a.py"] * 3


def test_normalize_clips_and_drops(repo: Path) -> None:
    raw = [PredSpan("pkg/a.py", 0, 99), PredSpan("missing.py", 1, 2), PredSpan("pkg/a.py", 30, 40)]
    out = normalize_spans(raw, repo)
    assert [(s.path, s.start, s.end) for s in out] == [("pkg/a.py", 1, 20)]


def test_ranked_functions(repo: Path) -> None:
    spans = [PredSpan("pkg/a.py", 11, 12), PredSpan("pkg/a.py", 1, 1)]
    assert ranked_functions(spans, repo) == ["pkg/a.py::g", "pkg/a.py::f"]


def test_run_instance_ok_scores(repo: Path) -> None:
    system = FakeSystem(spans=[PredSpan("pkg/a.py", 11, 13)])
    rec = run_instance(_inst(), _gold(), system, _snapshot_fn(repo))
    assert rec["status"] == "ok"
    assert rec["metrics"]["line_recall@100"] == 1.0
    assert rec["functions"] == ["pkg/a.py::g"]


def test_run_instance_error_scores_zero(repo: Path) -> None:
    system = FakeSystem(exc=RuntimeError("boom"))
    rec = run_instance(_inst(), _gold(), system, _snapshot_fn(repo))
    assert rec["status"] == "error"
    assert rec["metrics"]["line_recall@100"] == 0.0


def test_run_instance_timeout(repo: Path) -> None:
    ticks = iter([0.0, 1.0, 700.0])
    system = FakeSystem(spans=[PredSpan("pkg/a.py", 11, 13)])
    rec = run_instance(_inst(), _gold(), system, _snapshot_fn(repo), clock=lambda: next(ticks))
    assert rec["status"] == "timeout"
    assert rec["spans"] == []


def test_ledger_blocks_second_test_run(tmp_path: Path) -> None:
    ledger = tmp_path / "test_ledger.jsonl"
    ledger.write_text("", encoding="utf-8")
    append_ledger(
        ledger,
        {"system": "s", "config_id": "c1", "run_id": "r", "git_commit": "x", "utc": "t"},
    )
    with pytest.raises(TestBudgetError):
        check_ledger(ledger, "s", "c1")
    check_ledger(ledger, "s", "c2")


def test_run_resume_skips_done(tmp_path: Path, repo: Path) -> None:
    out = tmp_path / "out"
    instances = [_inst("o__n-1"), _inst("o__n-2")]
    gold = {"o__n-1": _gold("o__n-1"), "o__n-2": _gold("o__n-2")}
    ctx = RunContext("dev", "fake", {}, "default", out)
    run(ctx, instances, gold, FakeSystem(spans=[PredSpan("pkg/a.py", 12, 12)]), _snapshot_fn(repo))
    pred = out / "predictions.jsonl"
    lines = pred.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    pred.write_text(lines[0] + "\n", encoding="utf-8")
    system = FakeSystem(spans=[PredSpan("pkg/a.py", 12, 12)])
    summary = run(ctx, instances, gold, system, _snapshot_fn(repo), resume=True)
    assert system.locate_calls == 1
    assert len(pred.read_text(encoding="utf-8").splitlines()) == 2
    assert summary["status_counts"] == {"ok": 2}
