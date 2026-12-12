"""Bare clones and safe, byte-exact snapshot extraction (docs/EVAL.md §2)."""

from __future__ import annotations

import argparse
import os
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import BinaryIO

from eval.config import SPLIT_NAMES, data_root
from eval.data import Instance, load_split

REPO_URL = "https://github.com/{repo}.git"
GIT = ("git", "-c", "core.autocrlf=false", "-c", "core.eol=lf", "-c", "core.longpaths=true")

_BAD_CHARS = frozenset('<>:"|?*')
_RESERVED = frozenset(
    ["CON", "PRN", "AUX", "NUL"]
    + [f"COM{i}" for i in range(1, 10)]
    + [f"LPT{i}" for i in range(1, 10)]
)


class UnsafeArchiveError(RuntimeError):
    """A tar member has an absolute path or a `..` component."""


def bare_path(repo: str, root: Path | None = None) -> Path:
    return (root or data_root()) / "repos" / (repo.replace("/", "__") + ".git")


def ensure_clone(repo: str, root: Path | None = None) -> Path:
    """Full bare clone of github.com/<repo> (no --filter); atomic via a .tmp directory."""
    bare = bare_path(repo, root)
    if bare.exists():
        return bare
    bare.parent.mkdir(parents=True, exist_ok=True)
    tmp = bare.with_name(bare.name + ".tmp")
    if tmp.exists():
        _rmtree(tmp)
    subprocess.run(
        [*GIT, "clone", "--bare", "--quiet", REPO_URL.format(repo=repo), str(tmp)], check=True
    )
    os.replace(tmp, bare)
    return bare


def has_commit(bare: Path, sha: str) -> bool:
    proc = subprocess.run(
        [*GIT, "-C", str(bare), "cat-file", "-e", f"{sha}^{{commit}}"], capture_output=True
    )
    return proc.returncode == 0


def ensure_commit(repo: str, sha: str, root: Path | None = None) -> Path:
    bare = ensure_clone(repo, root)
    if not has_commit(bare, sha):
        subprocess.run([*GIT, "-C", str(bare), "fetch", "--quiet", "origin", sha])
        if not has_commit(bare, sha):
            raise RuntimeError(f"{repo}@{sha} not found")
    return bare


def is_windows_safe(relpath: str) -> bool:
    """False if any path component would be invalid on Windows (EVAL §2 step 2)."""
    for part in relpath.split("/"):
        if not part:
            continue
        if any(ch in _BAD_CHARS or ord(ch) < 32 for ch in part):
            return False
        if part.endswith((".", " ")):
            return False
        if part.split(".")[0].upper() in _RESERVED:
            return False
    return True


def _long(path: Path) -> str:
    """Path string usable past MAX_PATH on Windows (extended-length prefix)."""
    s = str(path.resolve())
    if os.name == "nt" and len(s) > 240 and not s.startswith("\\\\?\\"):
        return "\\\\?\\" + s
    return s


def extract_tar(stream: BinaryIO, dest: Path) -> list[str]:
    """Extract a tar stream byte-exactly into dest; return sorted skipped member names."""
    skipped: list[str] = []
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=stream, mode="r|") as tar:
        for member in tar:
            name = member.name
            if name.startswith("/") or ".." in name.split("/"):
                raise UnsafeArchiveError(name)
            if member.issym() or member.islnk():
                skipped.append(name)
                continue
            if member.isdir():
                continue
            if not is_windows_safe(name):
                skipped.append(name)
                continue
            if member.isfile():
                fh = tar.extractfile(member)
                assert fh is not None
                data = fh.read()
                target = dest / name
                os.makedirs(_long(target.parent), exist_ok=True)
                with open(_long(target), "wb") as out:
                    out.write(data)
    return sorted(skipped)


def materialize(bare: Path, commit: str, dest: Path) -> list[str]:
    """`git archive` the commit and extract it into dest (which must not exist)."""
    if dest.exists():
        raise FileExistsError(str(dest))
    with tempfile.TemporaryFile() as err:
        proc = subprocess.Popen(
            [*GIT, "-C", str(bare), "archive", "--format=tar", commit],
            stdout=subprocess.PIPE,
            stderr=err,
        )
        try:
            assert proc.stdout is not None
            skipped = extract_tar(proc.stdout, dest)
            # tarfile stops at the end-of-archive marker; drain git's trailing record
            # padding so git does not die on a closed pipe (non-zero exit, empty stderr).
            while proc.stdout.read(1 << 20):
                pass
        except BaseException:
            proc.kill()
            proc.wait()
            raise
        finally:
            if proc.stdout is not None:
                proc.stdout.close()
        rc = proc.wait()
        if rc != 0:
            err.seek(0)
            raise RuntimeError(err.read().decode("utf-8", errors="replace").strip())
    return skipped


def file_blob(bare: Path, commit: str, path: str) -> bytes | None:
    proc = subprocess.run(
        [*GIT, "-C", str(bare), "cat-file", "blob", f"{commit}:{path}"], capture_output=True
    )
    return proc.stdout if proc.returncode == 0 else None


def _on_rm_error(func, path, _exc_info) -> None:
    os.chmod(path, stat.S_IWRITE)
    func(path)


def _rmtree(path: Path) -> None:
    shutil.rmtree(_long(path), onerror=_on_rm_error)


@contextmanager
def snapshot(
    inst: Instance, root: Path | None = None, keep: bool = False
) -> Iterator[tuple[Path, list[str]]]:
    """Materialise inst.base_commit under <root>/snapshots/<instance_id>; delete afterwards."""
    bare = ensure_commit(inst.repo, inst.base_commit, root)
    dest = (root or data_root()) / "snapshots" / inst.instance_id
    if dest.exists():
        _rmtree(dest)
    try:
        skipped = materialize(bare, inst.base_commit, dest)
        yield dest, skipped
    finally:
        if not keep and dest.exists():
            _rmtree(dest)


def _dir_size(path: Path) -> int:
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    parser = argparse.ArgumentParser(prog="python -m eval.repos", description=__doc__)
    parser.add_argument("--split", required=True, choices=SPLIT_NAMES)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--clone-all", action="store_true")
    group.add_argument("--materialize", metavar="INSTANCE_ID")
    args = parser.parse_args(argv)
    instances = load_split(args.split)
    if args.clone_all:
        total = 0
        for repo in sorted({i.repo for i in instances}):
            size = _dir_size(ensure_clone(repo))
            total += size
            print(f"{repo}\t{size / 2**20:.0f} MB", flush=True)
        print(f"TOTAL\t{total / 2**30:.2f} GB")
        return 0
    by_id = {i.instance_id: i for i in instances}
    if args.materialize not in by_id:
        print(f"{args.materialize}: not in split {args.split}", file=sys.stderr)
        return 2
    with snapshot(by_id[args.materialize]) as (dest, skipped):
        n_files = sum(1 for p in dest.rglob("*") if p.is_file())
    print(f"{args.materialize}: {n_files} files, {len(skipped)} skipped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
