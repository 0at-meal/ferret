"""Gold change groups and gold lines from unified diffs (docs/EVAL.md §3, G1–G7)."""

from __future__ import annotations

from dataclasses import dataclass

from unidiff import PatchSet


@dataclass(frozen=True)
class RawGroup:
    path: str  # repo-relative, no "a/" prefix
    kind: str  # "modify" | "insert"
    removed: tuple[int, ...]  # source line numbers of removed lines (empty for insert)
    insert_after: int | None  # p from rule G6 (None for modify)


@dataclass(frozen=True)
class PatchGroups:
    files: tuple[str, ...]  # G3, sorted
    excluded_files: tuple[str, ...]  # G1, sorted
    groups: tuple[RawGroup, ...]  # in patch order


def read_lines(data: bytes) -> list[bytes]:
    """EVAL §2.4: split on b"\\n"; drop the final empty element if data ends with b"\\n"."""
    if data == b"":
        return []
    parts = data.split(b"\n")
    if data.endswith(b"\n"):
        parts = parts[:-1]
    return parts


def strip_prefix(name: str) -> str:
    if name.startswith(("a/", "b/")):
        return name[2:]
    return name


def patch_groups(patch: str) -> PatchGroups:
    files: list[str] = []
    excluded: list[str] = []
    groups: list[RawGroup] = []
    for f in PatchSet(patch):
        if f.is_added_file:
            excluded.append(strip_prefix(f.target_file))
            continue
        path = strip_prefix(f.source_file)
        files.append(path)
        for hunk in f:
            lines = list(hunk)
            last_src = hunk.source_start - 1
            i = 0
            while i < len(lines):
                if lines[i].is_added or lines[i].is_removed:
                    removed: list[int] = []
                    while i < len(lines) and (lines[i].is_added or lines[i].is_removed):
                        if lines[i].is_removed:
                            removed.append(lines[i].source_line_no)
                        i += 1
                    if removed:
                        groups.append(RawGroup(path, "modify", tuple(removed), None))
                        last_src = removed[-1]
                    else:
                        groups.append(RawGroup(path, "insert", (), last_src))
                else:
                    if lines[i].source_line_no is not None:
                        last_src = lines[i].source_line_no
                    i += 1
    return PatchGroups(tuple(sorted(files)), tuple(sorted(excluded)), tuple(groups))


def group_lines(g: RawGroup, n_lines: int) -> tuple[int, ...]:
    if g.kind == "modify":
        return g.removed
    p = g.insert_after
    assert p is not None
    return tuple(x for x in (p, p + 1) if 1 <= x <= n_lines)
