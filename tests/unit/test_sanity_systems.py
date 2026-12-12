from __future__ import annotations

from pathlib import Path

import pytest

import bench.systems.oracle as oracle_mod
from bench.registry import SYSTEMS
from bench.systems.oracle import OracleSystem
from bench.systems.random_lines import RandomLinesSystem
from eval.data import Instance
from eval.gold import Gold, Group
from eval.systems import PredSpan, load_system


def test_registry_names() -> None:
    assert set(SYSTEMS) >= {"oracle", "random_lines"}


def test_load_system_unknown() -> None:
    with pytest.raises(ValueError):
        load_system("nope", {})


def test_oracle_spans_from_gold(monkeypatch: pytest.MonkeyPatch) -> None:
    gold = Gold(
        instance_id="o__n-1",
        repo="o/n",
        base_commit="0" * 40,
        files=("a.py", "b.py"),
        lines={"a.py": (3, 4, 5, 9), "b.py": (7, 8)},
        groups=(Group("a.py", "modify", (3, 4, 5, 9)), Group("b.py", "insert", (7, 8))),
        functions=(),
        excluded_files=(),
    )
    inst = Instance("o__n-1", "o/n", "0" * 40, "", "bug")
    monkeypatch.setattr(oracle_mod, "load_gold", lambda split: {"o__n-1": gold})
    monkeypatch.setattr(oracle_mod, "load_split", lambda split: [inst])
    system = OracleSystem({})
    assert system.locate("bug", 200) == [
        PredSpan("a.py", 3, 5, 1.0),
        PredSpan("a.py", 9, 9, 1.0),
        PredSpan("b.py", 7, 8, 1.0),
    ]
    assert system.locate("other", 200) == []


def _repo(tmp_path: Path) -> Path:
    (tmp_path / "x.py").write_bytes(b"".join(b"x%d = 1\n" % i for i in range(50)))
    (tmp_path / "y.py").write_bytes(b"".join(b"y%d = 1\n" % i for i in range(5)))
    return tmp_path


def test_random_is_deterministic(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    a, b = RandomLinesSystem({"seed": 3}), RandomLinesSystem({"seed": 3})
    a.prepare(repo)
    b.prepare(repo)
    spans_a, spans_b = a.locate("q", 30), b.locate("q", 30)
    assert spans_a == spans_b
    assert sum(s.end - s.start + 1 for s in spans_a) >= 30


def test_random_respects_files(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    system = RandomLinesSystem({})
    system.prepare(repo)
    n = {"x.py": 50, "y.py": 5}
    for s in system.locate("some query", 100):
        assert s.path in n
        assert 1 <= s.start <= s.end <= n[s.path]
