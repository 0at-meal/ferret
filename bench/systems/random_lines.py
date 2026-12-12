"""Random 10-line windows over *.py files (lower bound; metric is not trivially gamed)."""

from __future__ import annotations

import hashlib
import random
from pathlib import Path

from eval.gold import read_lines
from eval.systems import PredSpan

WINDOW = 10


class RandomLinesSystem:
    name = "random_lines"

    def __init__(self, config: dict) -> None:
        self.seed = int(config.get("seed", 0))
        self.window = WINDOW
        self.files: list[tuple[str, int]] = []

    def prepare(self, repo_dir: Path) -> None:
        paths = sorted(p for p in repo_dir.rglob("*.py") if p.is_file())
        self.files = [
            (p.relative_to(repo_dir).as_posix(), len(read_lines(p.read_bytes()))) for p in paths
        ]

    def locate(self, query: str, budget_lines: int) -> list[PredSpan]:
        rng = random.Random(self.seed ^ int(hashlib.sha256(query.encode()).hexdigest()[:8], 16))
        files = [f for f in self.files if f[1] > 0]
        spans: list[PredSpan] = []
        total = 0
        while files and total < budget_lines:
            path, n = rng.choice(files)
            start = rng.randint(1, max(1, n - (self.window - 1)))
            end = min(n, start + self.window - 1)
            spans.append(PredSpan(path, start, end))
            total += end - start + 1
        return spans

    def close(self) -> None:
        self.files = []
