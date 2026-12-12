"""Evaluation harness: run loop, normalisation, timeouts, test ledger (docs/EVAL.md §5, §7)."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
import tomllib
import traceback
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path

from eval.config import HARNESS_BUDGET, INSTANCE_TIMEOUT_S, MAX_SPANS, SPLIT_NAMES
from eval.data import Instance, load_split
from eval.funcmap import innermost_id, scope_table
from eval.gold import Gold, load_gold, read_lines
from eval.metrics import aggregate, instance_metrics, ranked_files
from eval.systems import PredSpan, System, load_system

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = REPO_ROOT / "results"
LEDGER = RESULTS_DIR / "test_ledger.jsonl"
FUNCTIONS_LIMIT = 50
FILES_LIMIT = 20
VERSION_PACKAGES = ("ferret-loc", "mcp", "bm25s", "tree-sitter", "numpy", "pyarrow", "unidiff")


class TestBudgetError(RuntimeError):
    """The test ledger already has this (system, config_id)."""

    __test__ = False  # not a pytest test class


@dataclass
class RunContext:
    split: str
    system_name: str
    config: dict
    config_id: str
    out_dir: Path
    keep_snapshots: bool = False
    reproduce: bool = False


def config_id(config_path: Path | None) -> str:
    """First 12 hex chars of the config file's sha256; "default" without a config."""
    if config_path is None:
        return "default"
    return hashlib.sha256(Path(config_path).read_bytes()).hexdigest()[:12]


def _relpath(raw: str, repo_dir: Path) -> str | None:
    """Repo-relative POSIX path of a returned span path, or None if it leaves the repo."""
    path = raw.replace("\\", "/")
    if os.path.isabs(path) or (len(path) > 1 and path[1] == ":"):
        try:
            rel = Path(path).resolve().relative_to(repo_dir.resolve())
        except (ValueError, OSError):
            return None
        path = rel.as_posix()
    while path.startswith("./"):
        path = path[2:]
    if not path or ".." in path.split("/"):
        return None
    return path


def normalize_spans(raw: Sequence[PredSpan], repo_dir: Path) -> list[PredSpan]:
    """EVAL §5.4: relative POSIX paths, existing files only, clipped lines, first MAX_SPANS."""
    n_lines: dict[str, int | None] = {}
    out: list[PredSpan] = []
    for span in raw:
        rel = _relpath(str(span.path), repo_dir)
        if rel is None:
            continue
        if rel not in n_lines:
            f = repo_dir / rel
            n_lines[rel] = len(read_lines(f.read_bytes())) if f.is_file() else None
        n = n_lines[rel]
        if n is None:
            continue
        start, end = max(1, int(span.start)), min(n, int(span.end))
        if start > end:
            continue
        out.append(PredSpan(rel, start, end, float(span.score)))
        if len(out) >= MAX_SPANS:
            break
    return out


def ranked_functions(
    spans: Sequence[PredSpan], repo_dir: Path, limit: int = FUNCTIONS_LIMIT
) -> list[str]:
    """EVAL §4.4: innermost G8 id of each covered line, in span/line order, first `limit`."""
    tables: dict[str, list] = {}
    out: list[str] = []
    seen: set[str] = set()
    for span in spans:
        if span.path not in tables:
            f = repo_dir / span.path
            tables[span.path] = scope_table(span.path, f.read_bytes()) if f.is_file() else []
        table = tables[span.path]
        for line in range(span.start, span.end + 1):
            fid = innermost_id(table, span.path, line)
            if fid not in seen:
                seen.add(fid)
                out.append(fid)
                if len(out) >= limit:
                    return out
    return out


def run_instance(
    inst: Instance,
    gold: Gold,
    system: System,
    snapshot_fn: Callable,
    clock: Callable[[], float] = time.perf_counter,
) -> dict:
    """Snapshot -> prepare -> locate -> normalise -> score one instance (EVAL §5.2–§5.4)."""
    status, error = "ok", None
    spans: list[PredSpan] = []
    functions: list[str] = []
    index_s = query_s = 0.0
    skipped: list[str] = []
    with snapshot_fn(inst) as (repo_dir, skipped_paths):
        skipped = list(skipped_paths)
        t0 = clock()
        t1 = t0
        try:
            system.prepare(repo_dir)
            t1 = clock()
            raw = system.locate(inst.problem_statement, HARNESS_BUDGET)
            t2 = clock()
            index_s, query_s = t1 - t0, t2 - t1
            if t2 - t0 > INSTANCE_TIMEOUT_S:
                status = "timeout"
            else:
                spans = normalize_spans(raw, repo_dir)
                functions = ranked_functions(spans, repo_dir)
        except Exception:
            t_end = clock()
            index_s, query_s = t1 - t0, t_end - t1
            status, error = "error", traceback.format_exc()
            spans, functions = [], []
        if status == "timeout":
            spans, functions = [], []
    return {
        "instance_id": inst.instance_id,
        "status": status,
        "error": error,
        "spans": [[s.path, s.start, s.end, s.score] for s in spans],
        "files": ranked_files(spans)[:FILES_LIMIT],
        "functions": functions,
        "index_s": index_s,
        "query_s": query_s,
        "returned_lines": sum(s.end - s.start + 1 for s in spans),
        "skipped_paths": len(skipped),
        "skipped": skipped,
        "metrics": instance_metrics(spans, functions, gold),
    }


def _read_ledger(ledger: Path) -> list[dict]:
    if not ledger.exists():
        return []
    lines = ledger.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def check_ledger(ledger: Path, system: str, cfg_id: str) -> None:
    for entry in _read_ledger(ledger):
        if entry.get("system") == system and entry.get("config_id") == cfg_id:
            raise TestBudgetError(f"test budget used for {system}/{cfg_id}")


def append_ledger(ledger: Path, entry: dict) -> None:
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with open(ledger, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(entry, sort_keys=True) + "\n")


def _percentile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    import numpy as np

    return round(float(np.percentile(np.asarray(values, dtype=float), q)), 4)


def _git_commit() -> str:
    proc = subprocess.run(
        ["git", "-c", "core.autocrlf=false", "-C", str(REPO_ROOT), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
    )
    return proc.stdout.strip() if proc.returncode == 0 else "unknown"


def _versions() -> dict[str, str | None]:
    out: dict[str, str | None] = {}
    for pkg in VERSION_PACKAGES:
        try:
            out[pkg] = metadata.version(pkg)
        except metadata.PackageNotFoundError:
            out[pkg] = None
    return out


def _utc() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load_predictions(path: Path) -> list[dict]:
    """Valid records of predictions.jsonl; a torn last line (crash) is dropped."""
    if not path.exists():
        return []
    records = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return records


def run(
    ctx: RunContext,
    instances: list[Instance],
    gold: dict[str, Gold],
    system: System,
    snapshot_fn: Callable,
    resume: bool = False,
) -> dict:
    """Run every instance (instance_id order), write the five output files, return summary."""
    out = ctx.out_dir
    out.mkdir(parents=True, exist_ok=True)
    pred_path = out / "predictions.jsonl"
    utc_start = _utc()
    done: list[dict] = _load_predictions(pred_path) if resume else []
    done_ids = {r["instance_id"] for r in done}
    # Rewrite so that a torn line from an interrupted run disappears before appending.
    with open(pred_path, "w", encoding="utf-8", newline="\n") as fh:
        for r in done:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    log_mode = "a" if resume else "w"
    with (
        open(pred_path, "a", encoding="utf-8", newline="\n") as pred_fh,
        open(out / "log.txt", log_mode, encoding="utf-8", newline="\n") as log_fh,
    ):
        for inst in sorted(instances, key=lambda i: i.instance_id):
            if inst.instance_id in done_ids:
                continue
            rec = run_instance(inst, gold[inst.instance_id], system, snapshot_fn)
            pred_fh.write(json.dumps(rec, sort_keys=True) + "\n")
            pred_fh.flush()
            # "first line of the error" = the exception line ("Type: message"), which is the
            # last line of a traceback (its first line is always "Traceback ...").
            err = rec["error"].strip().splitlines()[-1] if rec["error"] else "-"
            skipped = ",".join(rec["skipped"]) or "-"
            log_fh.write(f"{inst.instance_id}\t{rec['status']}\t{skipped}\t{err}\n")
            log_fh.flush()
            print(
                f"{inst.instance_id}\t{rec['status']}\tLR@100={rec['metrics']['line_recall@100']}",
                file=sys.stderr,
                flush=True,
            )
    wanted = {i.instance_id for i in instances}
    records = [r for r in _load_predictions(pred_path) if r["instance_id"] in wanted]
    records.sort(key=lambda r: r["instance_id"])
    with open(out / "per_instance.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        for r in records:
            row = {"instance_id": r["instance_id"], "status": r["status"], **r["metrics"]}
            fh.write(json.dumps(row, sort_keys=True) + "\n")
    index_s = [r["index_s"] for r in records]
    query_s = [r["query_s"] for r in records]
    summary = {
        "split": ctx.split,
        "system": ctx.system_name,
        "config_id": ctx.config_id,
        "n": len(records),
        "status_counts": dict(sorted(Counter(r["status"] for r in records).items())),
        "metrics": aggregate([r["metrics"] for r in records]),
        "index_s_p50": _percentile(index_s, 50),
        "index_s_p95": _percentile(index_s, 95),
        "query_s_p50": _percentile(query_s, 50),
        "query_s_p95": _percentile(query_s, 95),
    }
    (out / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )
    run_info = {
        "git_commit": _git_commit(),
        "command": " ".join(sys.argv),
        "python": sys.version,
        "platform": platform.platform(),
        "machine": {"processor": platform.processor(), "cpu_count": os.cpu_count()},
        "utc_start": utc_start,
        "utc_end": _utc(),
        "versions": _versions(),
        "config": ctx.config,
        "resumed": resume,
    }
    (out / "run.json").write_text(
        json.dumps(run_info, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )
    return summary


def _print_summary(summary: dict, out_dir: Path) -> None:
    print(f"split={summary['split']} system={summary['system']} config_id={summary['config_id']}")
    print(f"status_counts {json.dumps(summary['status_counts'])}")
    width = max(len(k) for k in summary["metrics"])
    print(f"{'metric':<{width}}  {'mean':>7}  {'n':>4}")
    for key, val in summary["metrics"].items():
        mean = "-" if val["mean"] is None else f"{val['mean']:.2f}"
        print(f"{key:<{width}}  {mean:>7}  {val['n']:>4}")
    for key in ("index_s_p50", "index_s_p95", "query_s_p50", "query_s_p95"):
        print(f"{key:<{width}}  {summary[key]}")
    print(f"out_dir {out_dir}")


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(prog="python -m eval.run", description=__doc__)
    parser.add_argument("--split", required=True, choices=SPLIT_NAMES)
    parser.add_argument("--system", required=True)
    parser.add_argument("--config", type=Path, default=None)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--instances", default=None, help="comma-separated instance ids")
    parser.add_argument("--keep-snapshots", action="store_true")
    parser.add_argument("--resume", type=Path, default=None, metavar="RUN_DIR")
    parser.add_argument("--reproduce", action="store_true")
    args = parser.parse_args(argv)

    from eval.repos import snapshot

    config: dict = {}
    if args.config is not None:
        config = tomllib.loads(args.config.read_text(encoding="utf-8"))
    cfg_id = config_id(args.config)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
    name = f"{args.system}__{cfg_id}__{stamp}"
    if args.resume is not None:
        out_dir = args.resume
    elif args.reproduce:
        out_dir = RESULTS_DIR / "reproduce" / name
    else:
        out_dir = RESULTS_DIR / args.split / name
    ledgered = args.split == "test" and not args.reproduce
    if ledgered and args.resume is None:
        try:
            check_ledger(LEDGER, args.system, cfg_id)
        except TestBudgetError as exc:
            print(str(exc), file=sys.stderr)
            return 3

    instances = sorted(load_split(args.split), key=lambda i: i.instance_id)
    if args.instances:
        ids = set(args.instances.split(","))
        instances = [i for i in instances if i.instance_id in ids]
    if args.limit is not None:
        instances = instances[: args.limit]
    gold = load_gold(args.split)
    ctx = RunContext(
        split=args.split,
        system_name=args.system,
        config=config,
        config_id=cfg_id,
        out_dir=out_dir,
        keep_snapshots=args.keep_snapshots,
        reproduce=args.reproduce,
    )
    system = load_system(args.system, config)

    def snapshot_fn(inst: Instance):
        return snapshot(inst, keep=args.keep_snapshots)

    try:
        summary = run(ctx, instances, gold, system, snapshot_fn, resume=args.resume is not None)
    finally:
        system.close()
    if ledgered:
        append_ledger(
            LEDGER,
            {
                "system": args.system,
                "config_id": cfg_id,
                "run_id": out_dir.name,
                "git_commit": _git_commit(),
                "utc": _utc(),
            },
        )
    _print_summary(summary, out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
