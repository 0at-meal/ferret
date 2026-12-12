"""Line, file and function metrics (docs/EVAL.md §4.1–§4.4)."""

from __future__ import annotations

from collections.abc import Sequence

from eval.gold import Gold
from eval.systems import PredSpan

METRIC_KEYS: tuple[str, ...] = (
    "line_recall@50",
    "line_recall@100",
    "line_recall@200",
    "line_precision@100",
    "all_groups@100",
    "file_acc@1",
    "file_acc@3",
    "file_acc@5",
    "file_recall@5",
    "func_acc@5",
    "func_acc@10",
    "func_recall@10",
)


def cover(spans: Sequence[PredSpan], budget: int) -> list[tuple[str, int]]:
    """EVAL §4 expansion: spans in order, lines ascending, new pairs only, stop at budget."""
    seen: set[tuple[str, int]] = set()
    out: list[tuple[str, int]] = []
    if budget <= 0:
        return out
    for s in spans:
        for line in range(s.start, s.end + 1):
            pair = (s.path, line)
            if pair in seen:
                continue
            seen.add(pair)
            out.append(pair)
            if len(out) >= budget:
                return out
    return out


def ranked_files(spans: Sequence[PredSpan]) -> list[str]:
    """Distinct paths in span order."""
    out: list[str] = []
    seen: set[str] = set()
    for s in spans:
        if s.path not in seen:
            seen.add(s.path)
            out.append(s.path)
    return out


def _acc(gold: set[str], ranked: Sequence[str], k: int) -> float:
    return 1.0 if gold <= set(ranked[:k]) else 0.0


def _recall(gold: set[str], ranked: Sequence[str], k: int) -> float:
    return len(gold & set(ranked[:k])) / len(gold)


def instance_metrics(
    spans: Sequence[PredSpan], functions: Sequence[str], gold: Gold
) -> dict[str, float | None]:
    """All METRIC_KEYS in [0, 1]; None = instance not in that metric's denominator."""
    m: dict[str, float | None] = dict.fromkeys(METRIC_KEYS)
    g_lines = {(p, ln) for p, lines in gold.lines.items() for ln in lines}
    if g_lines:
        for b in (50, 100, 200):
            m[f"line_recall@{b}"] = len(set(cover(spans, b)) & g_lines) / len(g_lines)
        c100 = set(cover(spans, 100))
        m["line_precision@100"] = len(c100 & g_lines) / max(1, len(c100))
        ok = all(any((g.path, ln) in c100 for ln in g.lines) for g in gold.groups)
        m["all_groups@100"] = 1.0 if ok else 0.0
    if gold.files:
        files = ranked_files(spans)
        g_files = set(gold.files)
        for k in (1, 3, 5):
            m[f"file_acc@{k}"] = _acc(g_files, files, k)
        m["file_recall@5"] = _recall(g_files, files, 5)
    if gold.functions:
        g_funcs = set(gold.functions)
        for k in (5, 10):
            m[f"func_acc@{k}"] = _acc(g_funcs, functions, k)
        m["func_recall@10"] = _recall(g_funcs, functions, 10)
    return m


def aggregate(per_instance: Sequence[dict[str, float | None]]) -> dict[str, dict[str, float | int]]:
    """Per key: mean ×100 over non-None values (2 decimals) and n; absent counts as None.

    A key with n == 0 has mean None (no instance in its denominator)."""
    out: dict[str, dict] = {}
    for key in METRIC_KEYS:
        vals = [v for d in per_instance if (v := d.get(key)) is not None]
        mean = round(100 * sum(vals) / len(vals), 2) if vals else None
        out[key] = {"mean": mean, "n": len(vals)}
    return out
