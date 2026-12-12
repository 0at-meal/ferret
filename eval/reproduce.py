"""One-command reproduction: run every system in bench/reproduce.toml (docs/EVAL.md §9)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tomllib
from pathlib import Path

from eval.config import SPLIT_NAMES
from eval.report import summary_markdown
from eval.run import RESULTS_DIR

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLAN = Path("bench/reproduce.toml")


def load_plan(path: Path = DEFAULT_PLAN) -> list[tuple[str, str]]:
    """[(system name, config path or "")] in file order; an entry without name -> ValueError."""
    path = Path(path)
    if not path.is_absolute() and not path.exists():
        path = REPO_ROOT / path
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    plan: list[tuple[str, str]] = []
    for k, entry in enumerate(data.get("system", [])):
        name = entry.get("name")
        if not isinstance(name, str) or not name:
            raise ValueError(f"{path}: [[system]] entry {k} has no name")
        plan.append((name, str(entry.get("config", ""))))
    return plan


def _newest_run(split: str, name: str) -> Path | None:
    candidates = []
    for d in (RESULTS_DIR / "reproduce").glob(f"{name}__*"):
        summary = d / "summary.json"
        if summary.is_file():
            data = json.loads(summary.read_text(encoding="utf-8"))
            if data.get("split") == split and data.get("system") == name:
                candidates.append(d)
    return max(candidates, key=lambda d: d.name.rsplit("__", 1)[-1]) if candidates else None


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(prog="python -m eval.reproduce", description=__doc__)
    parser.add_argument("--split", required=True, choices=SPLIT_NAMES)
    args = parser.parse_args(argv)
    plan = load_plan()
    for name, config in plan:
        cmd = [sys.executable, "-m", "eval.run", "--split", args.split, "--system", name]
        cmd += ["--config", config] if config else []
        subprocess.run([*cmd, "--reproduce"], check=True, cwd=REPO_ROOT)
    dirs = [d for name, _ in plan if (d := _newest_run(args.split, name)) is not None]
    report = RESULTS_DIR / "reproduce" / "REPORT.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(summary_markdown(dirs), encoding="utf-8", newline="\n")
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
