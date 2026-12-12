"""Paired comparison of two runs on one metric (docs/EVAL.md §8)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from eval.config import PRIMARY_METRIC
from eval.stats import load_per_instance, paired


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(prog="python -m eval.compare", description=__doc__)
    parser.add_argument("run_a", type=Path)
    parser.add_argument("run_b", type=Path)
    parser.add_argument("--metric", default=PRIMARY_METRIC)
    args = parser.parse_args(argv)
    a = load_per_instance(args.run_a, args.metric)
    b = load_per_instance(args.run_b, args.metric)
    if set(a) != set(b):
        only_a, only_b = len(set(a) - set(b)), len(set(b) - set(a))
        print(f"instance sets differ: {only_a} only in A, {only_b} only in B", file=sys.stderr)
        return 2
    ids = sorted(a)
    res = paired([a[i] for i in ids], [b[i] for i in ids])
    print(
        f"Δ {args.metric} = {100 * res['delta']:+.2f} "
        f"(95% CI {100 * res['lo']:.2f}, {100 * res['hi']:.2f}), "
        f"σ_d = {res['sd']:.3f}, n = {res['n']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
