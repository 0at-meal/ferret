from __future__ import annotations

import textwrap

from eval.gold import RawGroup, group_lines, patch_groups, read_lines, strip_prefix

PATCH_MODIFY = textwrap.dedent(
    """\
    diff --git a/pkg/mod.py b/pkg/mod.py
    --- a/pkg/mod.py
    +++ b/pkg/mod.py
    @@ -2,4 +2,4 @@ def f():
         a = 1
    -    b = 2
    +    b = 3
         c = 4
         d = 5
    """
)

PATCH_INSERT = textwrap.dedent(
    """\
    diff --git a/pkg/cls.py b/pkg/cls.py
    --- a/pkg/cls.py
    +++ b/pkg/cls.py
    @@ -10,4 +10,6 @@ class A:
         def g(self):
             return 1
    +    def h(self):
    +        return 2
         def k(self):
             pass
    """
)

PATCH_TWO_GROUPS = textwrap.dedent(
    """\
    diff --git a/m.py b/m.py
    --- a/m.py
    +++ b/m.py
    @@ -1,6 +1,6 @@
    -x = 1
    +x = 10
     y = 2
     z = 3
     w = 4
    -v = 5
    +v = 50
     u = 6
    """
)

PATCH_NEW_AND_DOC = textwrap.dedent(
    """\
    diff --git a/new.py b/new.py
    new file mode 100644
    --- /dev/null
    +++ b/new.py
    @@ -0,0 +1,2 @@
    +def n():
    +    return 1
    diff --git a/setup.cfg b/setup.cfg
    --- a/setup.cfg
    +++ b/setup.cfg
    @@ -1,3 +1,4 @@
     [metadata]
     name = x
    +version = 1
     author = y
    """
)


def test_read_lines() -> None:
    assert read_lines(b"a\nb\n") == [b"a", b"b"]
    assert read_lines(b"a\nb") == [b"a", b"b"]
    assert read_lines(b"a\r\nb\n") == [b"a\r", b"b"]
    assert read_lines(b"") == []


def test_modify() -> None:
    pg = patch_groups(PATCH_MODIFY)
    assert pg.files == ("pkg/mod.py",)
    assert pg.groups == (RawGroup("pkg/mod.py", "modify", (3,), None),)


def test_insert_between_methods() -> None:
    pg = patch_groups(PATCH_INSERT)
    assert pg.groups == (RawGroup("pkg/cls.py", "insert", (), 11),)
    assert group_lines(pg.groups[0], 100) == (11, 12)


def test_two_groups_one_hunk() -> None:
    pg = patch_groups(PATCH_TWO_GROUPS)
    assert [g.removed for g in pg.groups] == [(1,), (5,)]
    assert [g.kind for g in pg.groups] == ["modify", "modify"]


def test_new_file_excluded_and_non_python_kept() -> None:
    pg = patch_groups(PATCH_NEW_AND_DOC)
    assert pg.files == ("setup.cfg",)
    assert pg.excluded_files == ("new.py",)
    assert len(pg.groups) == 1
    assert pg.groups[0].kind == "insert"
    assert pg.groups[0].insert_after == 2


def test_insert_at_end_of_file_clips() -> None:
    assert group_lines(RawGroup("m.py", "insert", (), 4), 4) == (4,)
    assert group_lines(RawGroup("m.py", "insert", (), 4), 10) == (4, 5)


def test_insert_at_top_clips() -> None:
    assert group_lines(RawGroup("m.py", "insert", (), 0), 10) == (1,)


def test_strip_prefix() -> None:
    assert strip_prefix("a/x/y.py") == "x/y.py"
    assert strip_prefix("b/z.py") == "z.py"
    assert strip_prefix("c.py") == "c.py"
