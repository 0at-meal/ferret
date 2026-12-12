"""Baseline B1: BM25 over function units (stdlib ast + bm25s), independent of Ferret."""

from __future__ import annotations

import ast
import re
from pathlib import Path

import bm25s

from eval.gold import read_lines
from eval.systems import PredSpan

EXCLUDE_DIRS = frozenset({".git", "node_modules", ".venv", "venv", "build", "dist", "__pycache__"})
STOP = frozenset(
    {
        "the", "a", "an", "and", "or", "of", "to", "in", "is", "it", "for", "on", "with",
        "as", "be", "this", "that", "by", "at", "from", "not", "are", "was", "if", "self",
        "def", "return", "none", "true", "false",
    }
)  # fmt: skip
_CAMEL = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
_WORD = re.compile(r"[A-Za-z][A-Za-z0-9]*")
_FUNC_NODES = (ast.FunctionDef, ast.AsyncFunctionDef)


def tok(text: str) -> list[str]:
    text = _CAMEL.sub(" ", text.replace("_", " "))
    return [w for w in (m.lower() for m in _WORD.findall(text)) if len(w) >= 2 and w not in STOP]


def units_for_file(rel: str, data: bytes) -> list[tuple[int, int]]:
    """Function spans (any depth, decorators included), else the whole file; sorted."""
    n = len(read_lines(data))
    spans: list[tuple[int, int]] = []
    try:
        tree = ast.parse(data.decode("utf-8", errors="replace"))
    except (SyntaxError, ValueError, RecursionError):
        tree = None
    if tree is not None:
        for node in ast.walk(tree):
            if isinstance(node, _FUNC_NODES) and node.end_lineno is not None:
                start = min([d.lineno for d in node.decorator_list] + [node.lineno])
                spans.append((start, node.end_lineno))
    if not spans:
        return [(1, n)] if n > 0 else []
    return sorted(spans, key=lambda s: (s[0], -s[1]))


class BM25FunctionSystem:
    name = "bm25_function"

    def __init__(self, config: dict) -> None:
        self._units: list[tuple[str, int, int]] = []
        self._bm25: bm25s.BM25 | None = None

    def prepare(self, repo_dir: Path) -> None:
        repo_dir = Path(repo_dir)
        units: list[tuple[str, int, int]] = []
        corpus: list[list[str]] = []
        paths = sorted(
            (p.relative_to(repo_dir).as_posix(), p)
            for p in repo_dir.rglob("*.py")
            if p.is_file() and not (set(p.relative_to(repo_dir).parts[:-1]) & EXCLUDE_DIRS)
        )
        for rel, path in paths:
            data = path.read_bytes()
            lines = read_lines(data)
            header = re.sub(r"[/._]", " ", rel)
            for start, end in units_for_file(rel, data):
                body = b"\n".join(lines[start - 1 : end]).decode("utf-8", errors="replace")
                units.append((rel, start, end))
                corpus.append(tok(header + "\n" + body))
        self._units = units
        self._bm25 = None
        if units:
            bm25 = bm25s.BM25(k1=1.2, b=0.75)
            bm25.index(corpus, show_progress=False)
            self._bm25 = bm25

    def locate(self, query: str, budget_lines: int) -> list[PredSpan]:
        q = tok(query)
        if not q or self._bm25 is None:
            return []
        scores = self._bm25.get_scores(q)
        order = sorted(
            range(len(self._units)),
            key=lambda i: (-float(scores[i]), self._units[i][0], self._units[i][1]),
        )
        out: list[PredSpan] = []
        total = 0
        for i in order:
            if total >= budget_lines:
                break
            path, start, end = self._units[i]
            out.append(PredSpan(path, start, end, float(scores[i])))
            total += end - start + 1
        return out

    def close(self) -> None:
        self._units = []
        self._bm25 = None
