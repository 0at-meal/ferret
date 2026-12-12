"""Oracle system: returns the gold lines (upper bound; proves the scorer)."""

from __future__ import annotations

import hashlib
from pathlib import Path

from eval.data import load_split
from eval.gold import Gold, load_gold
from eval.systems import PredSpan


def _runs(lines: tuple[int, ...]) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    for ln in sorted(set(lines)):
        if out and ln == out[-1][1] + 1:
            out[-1] = (out[-1][0], ln)
        else:
            out.append((ln, ln))
    return out


class OracleSystem:
    name = "oracle"

    def __init__(self, config: dict) -> None:
        split = config.get("split", "dev")
        data_split = "test" if split == "test" else "dev"
        gold = load_gold(data_split)
        # Some dev instances share an identical problem statement (OD-13); such a hash maps
        # to several golds and is resolved by the snapshot directory name (= instance_id,
        # EVAL §2) recorded in prepare().
        self._by_query: dict[str, list[Gold]] = {}
        for inst in load_split(data_split):
            if inst.instance_id not in gold:
                continue
            key = hashlib.sha256(inst.problem_statement.encode()).hexdigest()
            self._by_query.setdefault(key, []).append(gold[inst.instance_id])
        self._current: str | None = None

    def prepare(self, repo_dir: Path) -> None:
        self._current = Path(repo_dir).name

    def locate(self, query: str, budget_lines: int) -> list[PredSpan]:
        candidates = self._by_query.get(hashlib.sha256(query.encode()).hexdigest(), [])
        if len(candidates) > 1:
            candidates = [g for g in candidates if g.instance_id == self._current]
        if len(candidates) != 1:
            return []
        gold = candidates[0]
        return [
            PredSpan(g.path, start, end, 1.0) for g in gold.groups for start, end in _runs(g.lines)
        ]

    def close(self) -> None:
        return None
