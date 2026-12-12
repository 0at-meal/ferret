"""Markdown table of run summaries with bootstrap 95% CIs (docs/EVAL.md §4, §8)."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from eval.metrics import METRIC_KEYS
from eval.stats import bootstrap_ci, load_per_instance


def summary_markdown(run_dirs: Sequence[Path], metrics: Sequence[str] = METRIC_KEYS) -> str:
    header = ["system", "config_id", "split", "n", *metrics]
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for run_dir in run_dirs:
        run_dir = Path(run_dir)
        summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
        cells = [summary["system"], summary["config_id"], summary["split"], str(summary["n"])]
        for metric in metrics:
            values = list(load_per_instance(run_dir, metric).values())
            if not values:
                cells.append("-")
                continue
            mean, lo, hi = bootstrap_ci(values)
            cells.append(f"{100 * mean:.2f} [{100 * lo:.2f}, {100 * hi:.2f}]")
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(prog="python -m eval.report", description=__doc__)
    parser.add_argument("run_dirs", nargs="+", type=Path)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    text = summary_markdown(args.run_dirs)
    if args.out is None:
        sys.stdout.write(text)
    else:
        args.out.write_text(text, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
