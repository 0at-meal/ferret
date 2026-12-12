"""Percentile bootstrap CIs and paired comparisons (docs/EVAL.md §8)."""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

import numpy as np

from eval.config import BOOTSTRAP_RESAMPLES, BOOTSTRAP_SEED


def bootstrap_ci(
    values: Sequence[float], resamples: int = BOOTSTRAP_RESAMPLES, seed: int = BOOTSTRAP_SEED
) -> tuple[float, float, float]:
    """(mean, 2.5th percentile, 97.5th percentile) of bootstrap means, in [0, 1] units."""
    x = np.asarray(values, dtype=float)
    if x.size == 0:
        raise ValueError("bootstrap_ci: no values")
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(x), size=(resamples, len(x)))
    means = x[idx].mean(axis=1)
    return (
        float(x.mean()),
        float(np.percentile(means, 2.5)),
        float(np.percentile(means, 97.5)),
    )


def paired(
    a: Sequence[float],
    b: Sequence[float],
    resamples: int = BOOTSTRAP_RESAMPLES,
    seed: int = BOOTSTRAP_SEED,
) -> dict[str, float]:
    """Bootstrap of per-instance differences a − b: delta, lo, hi, sd (population), n."""
    xa, xb = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if xa.shape != xb.shape:
        raise ValueError(f"paired: length mismatch {len(xa)} != {len(xb)}")
    d = xa - xb
    mean, lo, hi = bootstrap_ci(d, resamples, seed)
    return {"delta": mean, "lo": lo, "hi": hi, "sd": float(np.std(d)), "n": len(d)}


def load_per_instance(run_dir: Path, metric: str) -> dict[str, float]:
    """instance_id -> metric value from per_instance.jsonl, skipping None."""
    out: dict[str, float] = {}
    with open(Path(run_dir) / "per_instance.jsonl", encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            row = json.loads(line)
            value = row.get(metric)
            if value is not None:
                out[row["instance_id"]] = float(value)
    return out
