"""Pinned dataset download, sha256 verification and instance loading (docs/EVAL.md §1)."""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import os
import sys
import urllib.request
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from eval.config import DEV25_SIZE, FIELDS, SPLIT_NAMES, SPLITS, data_root

_CHUNK = 1 << 20


@dataclass(frozen=True)
class Instance:
    instance_id: str
    repo: str  # "owner/name"
    base_commit: str  # 40-hex sha
    patch: str  # gold patch (unified diff)
    problem_statement: str


class DataIntegrityError(RuntimeError):
    """Downloaded or cached file does not match the pinned sha256."""


def sha256_file(path: Path) -> str:
    """Lowercase hex sha256 of a file, read in 1 MiB chunks."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while chunk := fh.read(_CHUNK):
            h.update(chunk)
    return h.hexdigest()


def download(url: str, dest: Path) -> None:
    """Stream `url` into `dest` via a `.part` file; remove the `.part` file on any error."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    if part.exists():
        part.unlink()
    request = urllib.request.Request(url, headers={"User-Agent": "ferret-eval/0.1"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response, open(part, "wb") as out:
            while chunk := response.read(_CHUNK):
                out.write(chunk)
        os.replace(part, dest)
    except BaseException:
        with contextlib.suppress(OSError):
            part.unlink()
        raise


def ensure_parquet(split: str, root: Path | None = None) -> Path:
    """Return the cached, sha256-verified parquet of `split` ("test" or "dev")."""
    if split not in ("test", "dev"):
        raise ValueError(f"ensure_parquet: split must be 'test' or 'dev', got {split!r}")
    source = SPLITS[split]
    dest = (root or data_root()) / "datasets" / f"{split}.parquet"
    if dest.exists() and sha256_file(dest) == source.sha256:
        return dest
    download(source.url, dest)
    got = sha256_file(dest)
    if got != source.sha256:
        dest.unlink()
        raise DataIntegrityError(f"{split}: sha256 {got} != pinned {source.sha256}")
    return dest


def read_instances(parquet_path: Path) -> list[Instance]:
    """Read only the allowed FIELDS; return instances sorted by instance_id."""
    import pyarrow.parquet as pq

    rows = pq.read_table(parquet_path, columns=list(FIELDS)).to_pylist()
    instances = [Instance(**{k: row[k] for k in FIELDS}) for row in rows]
    return sorted(instances, key=lambda i: i.instance_id)


def dev25_ids(dev_ids: Iterable[str], k: int = DEV25_SIZE) -> list[str]:
    """The k ids with the smallest sha256(id) hex digest, in that order."""
    return sorted(dev_ids, key=lambda i: hashlib.sha256(i.encode("utf-8")).hexdigest())[:k]


def load_split(split: str, root: Path | None = None) -> list[Instance]:
    """Instances of "test", "dev" (sorted by id) or "dev25" (in dev25_ids order)."""
    if split in ("test", "dev"):
        instances = read_instances(ensure_parquet(split, root))
        want = SPLITS[split].rows
        if len(instances) != want:
            raise DataIntegrityError(f"{split}: {len(instances)} rows != pinned {want}")
        return instances
    if split == "dev25":
        by_id = {i.instance_id: i for i in load_split("dev", root)}
        return [by_id[i] for i in dev25_ids(by_id)]
    raise ValueError(f"unknown split {split!r}; expected one of {SPLIT_NAMES}")


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(prog="python -m eval.data", description=__doc__)
    parser.add_argument("--split", required=True, choices=SPLIT_NAMES)
    parser.add_argument("--check", action="store_true", help="load and verify the split")
    args = parser.parse_args(argv)
    if not args.check:
        parser.print_help(sys.stdout)
        return 2
    try:
        instances = load_split(args.split)
    except DataIntegrityError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    if args.split == "dev25":
        print(f"dev25: {len(instances)} instances, sha256 OK, first={instances[0].instance_id}")
    else:
        print(f"{args.split}: {len(instances)} instances, sha256 OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
