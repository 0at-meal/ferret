from __future__ import annotations

from eval.funcmap import innermost_id, insert_function_id, scope_table
from eval.gold import Group, derive_gold, gold_from_json, gold_to_json
from eval.tests.test_gold import PATCH_INSERT

SRC = b"""import os

@decorator
def top(a):
    return a

class A:
    x = 1

    def m(self):
        def inner():
            return 2
        return inner()

    def n(self):
        pass
"""

_LINES20 = (
    ["class A:"]
    + [f"    v{i} = {i}" for i in range(2, 10)]
    + ["    def g(self):", "        return 1", "    def k(self):", "        pass"]
    + [f"    w{i} = {i}" for i in range(14, 21)]
)
SRC20 = ("\n".join(_LINES20) + "\n").encode()


def _gold_insert():
    return derive_gold(
        "o__n-1",
        "o/n",
        "0" * 40,
        PATCH_INSERT,
        lambda p: SRC20 if p == "pkg/cls.py" else None,
    )


def test_scope_table() -> None:
    assert scope_table("f.py", SRC) == [
        ("f.py::top", 3, 5),
        ("f.py::A", 7, 16),
        ("f.py::A.m", 10, 13),
        ("f.py::A.m.inner", 11, 12),
        ("f.py::A.n", 15, 16),
    ]


def test_innermost() -> None:
    table = scope_table("f.py", SRC)
    assert innermost_id(table, "f.py", 12) == "f.py::A.m.inner"
    assert innermost_id(table, "f.py", 13) == "f.py::A.m"
    assert innermost_id(table, "f.py", 8) == "f.py::A"
    assert innermost_id(table, "f.py", 1) == "f.py::<module>"
    assert innermost_id(table, "f.py", 3) == "f.py::top"


def test_insert_between_methods() -> None:
    table = scope_table("f.py", SRC)
    assert insert_function_id(table, "f.py", 13) == "f.py::A"


def test_insert_inside_function() -> None:
    table = scope_table("f.py", SRC)
    assert insert_function_id(table, "f.py", 4) == "f.py::top"


def test_non_python_and_syntax_error() -> None:
    assert scope_table("x.cfg", b"a=1\n") == []
    assert scope_table("bad.py", b"def (:\n") == []


def test_derive_gold_insert() -> None:
    gold = _gold_insert()
    assert gold.groups == (Group("pkg/cls.py", "insert", (11, 12)),)
    assert gold.lines == {"pkg/cls.py": (11, 12)}
    assert gold.files == ("pkg/cls.py",)
    assert gold.functions == ("pkg/cls.py::A",)


def test_json_roundtrip() -> None:
    g = _gold_insert()
    assert gold_from_json(gold_to_json(g)) == g
