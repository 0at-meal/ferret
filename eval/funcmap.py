"""Line -> function id mapping with stdlib `ast` (docs/EVAL.md §3, G8–G9). Never Ferret code."""

from __future__ import annotations

import ast

Scope = tuple[str, int, int]  # (id, start, end) 1-based inclusive

_SCOPE_NODES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


def scope_table(path: str, source: bytes) -> list[Scope]:
    """All function/class scopes of a .py file, sorted by (start, -end); [] if unparseable."""
    if not path.endswith(".py"):
        return []
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return []
    out: list[Scope] = []

    def walk(node: ast.AST, stack: list[str]) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, _SCOPE_NODES):
                start = min([d.lineno for d in child.decorator_list] + [child.lineno])
                end = child.end_lineno
                assert end is not None
                qual = [*stack, child.name]
                out.append((f"{path}::{'.'.join(qual)}", start, end))
                walk(child, qual)
            else:
                walk(child, stack)

    walk(tree, [])
    return sorted(out, key=lambda s: (s[1], -s[2]))


def chain(table: list[Scope], line: int) -> list[Scope]:
    """Scopes containing `line`, outermost first."""
    return [s for s in table if s[1] <= line <= s[2]]


def innermost_id(table: list[Scope], path: str, line: int) -> str:
    c = chain(table, line)
    return c[-1][0] if c else f"{path}::<module>"


def insert_function_id(table: list[Scope], path: str, p: int) -> str:
    """Deepest scope containing both p and p+1 (G9 insert rule); else the module id."""
    both = [s for s in chain(table, p) if s[1] <= p + 1 <= s[2]]
    return both[-1][0] if both else f"{path}::<module>"
