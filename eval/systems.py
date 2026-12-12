"""Evaluation boundary between the harness and systems under test (ARCHITECTURE §3.1)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class PredSpan:
    path: str  # repo-relative POSIX path (harness normalises)
    start: int  # 1-based inclusive
    end: int  # 1-based inclusive
    score: float = 0.0


class System(Protocol):
    name: str

    def prepare(self, repo_dir: Path) -> None: ...  # index the snapshot

    def locate(self, query: str, budget_lines: int) -> list[PredSpan]: ...  # ranked

    def close(self) -> None: ...  # free resources


def load_system(name: str, config: dict) -> System:
    """Instantiate a registered system: bench.registry.SYSTEMS[name](config)."""
    from bench.registry import SYSTEMS

    try:
        factory = SYSTEMS[name]
    except KeyError:
        raise ValueError(f"unknown system {name!r}; known: {sorted(SYSTEMS)}") from None
    return factory(config)
