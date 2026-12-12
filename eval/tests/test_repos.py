from __future__ import annotations

import io
import subprocess
import tarfile
from pathlib import Path

import pytest

import eval.repos
from eval.data import Instance
from eval.repos import (
    UnsafeArchiveError,
    extract_tar,
    file_blob,
    is_windows_safe,
    materialize,
    snapshot,
)

GITC = ("git", "-c", "core.autocrlf=false")


def _tar(members: list[tuple[str, bytes | None, str | None]]) -> io.BytesIO:
    """members: (name, data, symlink_target). data None + target set -> symlink."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        for name, data, target in members:
            info = tarfile.TarInfo(name)
            if target is not None:
                info.type = tarfile.SYMTYPE
                info.linkname = target
                tar.addfile(info)
            else:
                assert data is not None
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))
    buf.seek(0)
    return buf


@pytest.fixture()
def git_repo(tmp_path: Path) -> tuple[Path, str]:
    work = tmp_path / "work"
    subprocess.run([*GITC, "init", "-q", str(work)], check=True)
    subprocess.run([*GITC, "-C", str(work), "config", "user.name", "t"], check=True)
    subprocess.run([*GITC, "-C", str(work), "config", "user.email", "t@example.com"], check=True)
    (work / "a.py").write_bytes(b"one\r\ntwo\n")
    (work / "pkg").mkdir()
    (work / "pkg" / "m.py").write_bytes(b"def f():\n    return 1\n")
    subprocess.run([*GITC, "-C", str(work), "add", "-A"], check=True)
    subprocess.run([*GITC, "-C", str(work), "commit", "-q", "-m", "init"], check=True)
    bare = tmp_path / "bare.git"
    subprocess.run([*GITC, "clone", "--bare", "-q", str(work), str(bare)], check=True)
    sha = subprocess.run(
        [*GITC, "-C", str(bare), "rev-parse", "HEAD"], check=True, capture_output=True, text=True
    ).stdout.strip()
    return bare, sha


def test_is_windows_safe() -> None:
    assert is_windows_safe("a/b.py")
    assert is_windows_safe("pkg/__init__.py")
    for bad in ("a/b:c.py", "con.py", "x/COM1.txt", "a/b.", "a/b ", "a/b?.py"):
        assert not is_windows_safe(bad), bad


def test_extract_tar_writes_bytes_unchanged(tmp_path: Path) -> None:
    stream = _tar([("a.py", b"x\r\ny\n", None), ("sub/b.py", b"z", None)])
    dest = tmp_path / "out"
    assert extract_tar(stream, dest) == []
    assert (dest / "a.py").read_bytes() == b"x\r\ny\n"
    assert (dest / "sub" / "b.py").read_bytes() == b"z"


def test_extract_tar_skips_symlink_and_bad_names(tmp_path: Path) -> None:
    stream = _tar(
        [
            ("link.py", None, "a.py"),
            ("bad:name.py", b"1", None),
            ("aux.py", b"2", None),
            ("ok.py", b"3", None),
        ]
    )
    dest = tmp_path / "out"
    assert extract_tar(stream, dest) == ["aux.py", "bad:name.py", "link.py"]
    assert sorted(p.name for p in dest.iterdir()) == ["ok.py"]


def test_extract_tar_rejects_traversal(tmp_path: Path) -> None:
    stream = _tar([("../evil.py", b"x", None)])
    with pytest.raises(UnsafeArchiveError):
        extract_tar(stream, tmp_path / "out")


def test_materialize_from_local_repo(tmp_path: Path, git_repo: tuple[Path, str]) -> None:
    bare, sha = git_repo
    snap = tmp_path / "snap"
    assert materialize(bare, sha, snap) == []
    assert (snap / "a.py").read_bytes() == b"one\r\ntwo\n"
    assert (snap / "pkg" / "m.py").exists()


def test_file_blob(git_repo: tuple[Path, str]) -> None:
    bare, sha = git_repo
    assert file_blob(bare, sha, "a.py") == b"one\r\ntwo\n"
    assert file_blob(bare, sha, "missing.py") is None


def test_snapshot_context_deletes(
    tmp_path: Path, git_repo: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    bare, sha = git_repo
    monkeypatch.setattr(eval.repos, "ensure_commit", lambda repo, commit, root=None: bare)
    inst = Instance("o__n-1", "o/n", sha, "", "issue")
    root = tmp_path / "root"
    with snapshot(inst, root=root) as (dest, skipped):
        assert dest.is_dir()
        assert (dest / "a.py").exists()
        assert skipped == []
    assert not dest.exists()
