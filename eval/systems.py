"""Evaluation boundary between the harness and systems under test (ARCHITECTURE §3.1)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PredSpan:
    path: str  # repo-relative POSIX path (harness normalises)
    start: int  # 1-based inclusive
    end: int  # 1-based inclusive
    score: float = 0.0
