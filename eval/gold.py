"""Gold change groups and gold lines from unified diffs (docs/EVAL.md §3, G1–G7)."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from unidiff import PatchSet

from eval.funcmap import innermost_id, insert_function_id, scope_table

DATA_DIR = Path(__file__).resolve().parent / "data"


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


@dataclass(frozen=True)
class Group:
    path: str
    kind: str
    lines: tuple[int, ...]


@dataclass(frozen=True)
class Gold:
    instance_id: str
    repo: str
    base_commit: str
    files: tuple[str, ...]
    lines: dict[str, tuple[int, ...]]
    groups: tuple[Group, ...]
    functions: tuple[str, ...]
    excluded_files: tuple[str, ...]


def derive_gold(
    instance_id: str,
    repo: str,
    base_commit: str,
    patch: str,
    get_source: Callable[[str], bytes | None],
) -> Gold:
    """Complete gold record (EVAL §3 G1–G9); get_source returns base-commit bytes per path."""
    pg = patch_groups(patch)
    sources: dict[str, bytes] = {}
    tables: dict[str, list] = {}
    groups: list[Group] = []
    lines: dict[str, set[int]] = {}
    functions: set[str] = set()
    for g in pg.groups:
        if g.path not in sources:
            sources[g.path] = get_source(g.path) or b""
            tables[g.path] = scope_table(g.path, sources[g.path])
        n = len(read_lines(sources[g.path]))
        glines = group_lines(g, n)
        groups.append(Group(g.path, g.kind, glines))
        if glines:
            lines.setdefault(g.path, set()).update(glines)
        table = tables[g.path]
        if g.kind == "modify":
            functions.update(innermost_id(table, g.path, ln) for ln in glines)
        else:
            assert g.insert_after is not None
            functions.add(insert_function_id(table, g.path, g.insert_after))
    return Gold(
        instance_id=instance_id,
        repo=repo,
        base_commit=base_commit,
        files=pg.files,
        lines={p: tuple(sorted(v)) for p, v in sorted(lines.items())},
        groups=tuple(groups),
        functions=tuple(sorted(functions)),
        excluded_files=pg.excluded_files,
    )


def gold_to_json(g: Gold) -> str:
    obj = {
        "instance_id": g.instance_id,
        "repo": g.repo,
        "base_commit": g.base_commit,
        "files": list(g.files),
        "lines": {p: list(v) for p, v in g.lines.items()},
        "groups": [{"path": x.path, "kind": x.kind, "lines": list(x.lines)} for x in g.groups],
        "functions": list(g.functions),
        "excluded_files": list(g.excluded_files),
    }
    return json.dumps(obj, sort_keys=True)


def gold_from_json(s: str) -> Gold:
    obj = json.loads(s)
    return Gold(
        instance_id=obj["instance_id"],
        repo=obj["repo"],
        base_commit=obj["base_commit"],
        files=tuple(obj["files"]),
        lines={p: tuple(v) for p, v in obj["lines"].items()},
        groups=tuple(Group(x["path"], x["kind"], tuple(x["lines"])) for x in obj["groups"]),
        functions=tuple(obj["functions"]),
        excluded_files=tuple(obj["excluded_files"]),
    )


def load_gold(split: str) -> dict[str, Gold]:
    """Gold by instance id from eval/data ("dev25" = gold_dev filtered by splits.json)."""
    if split == "dev25":
        dev = load_gold("dev")
        ids = json.loads((DATA_DIR / "splits.json").read_text(encoding="utf-8"))["dev25"]
        return {i: dev[i] for i in ids}
    if split not in ("test", "dev"):
        raise ValueError(f"unknown split {split!r}")
    out: dict[str, Gold] = {}
    with open(DATA_DIR / f"gold_{split}.jsonl", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                g = gold_from_json(line)
                out[g.instance_id] = g
    return out
