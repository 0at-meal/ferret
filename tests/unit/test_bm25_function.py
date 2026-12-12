from __future__ import annotations

from pathlib import Path

from bench.systems.bm25_function import BM25FunctionSystem, tok, units_for_file


def test_tok() -> None:
    assert tok("getHTTPResponse_code in the parser") == ["get", "httpresponse", "code", "parser"]


def test_units_functions_and_nested() -> None:
    src = b"def a():\n    def b(): pass\n"
    assert units_for_file("m.py", src) == [(1, 2), (2, 2)]


def test_units_whole_file_when_no_function() -> None:
    assert units_for_file("m.py", b"x = 1\ny = 2\n") == [(1, 2)]


def test_ranking_prefers_matching_function(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_bytes(
        b"def parse_date(s):\n"
        b"    return s.split('-')\n"
        b"\n"
        b"def render_html(t):\n"
        b"    return '<p>' + t + '</p>'\n"
    )
    system = BM25FunctionSystem({})
    system.prepare(tmp_path)
    spans = system.locate("parse date fails", 100)
    assert (spans[0].path, spans[0].start, spans[0].end) == ("a.py", 1, 2)


def test_budget_stops(tmp_path: Path) -> None:
    src = b"".join(b"def func_%02d(): return 1\n" % i for i in range(30))
    (tmp_path / "f.py").write_bytes(src)
    system = BM25FunctionSystem({})
    system.prepare(tmp_path)
    assert len(system.locate("func", 5)) == 5
