from __future__ import annotations

from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

import eval.data
from eval.config import SplitSource
from eval.data import (
    DataIntegrityError,
    dev25_ids,
    ensure_parquet,
    load_split,
    read_instances,
    sha256_file,
)


def _write_fixture(path: Path, ids: list[str]) -> Path:
    rows = [
        {
            "instance_id": i,
            "repo": "owner/name",
            "base_commit": "0" * 40,
            "patch": "diff --git a/x.py b/x.py\n",
            "problem_statement": f"issue {i}",
            "hints_text": "leak",
        }
        for i in ids
    ]
    pq.write_table(pa.Table.from_pylist(rows), path)
    return path


def test_sha256_file_known_value(tmp_path: Path) -> None:
    p = tmp_path / "abc.bin"
    p.write_bytes(b"abc")
    assert sha256_file(p) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_read_instances_sorted_and_fields_only(tmp_path: Path) -> None:
    src = _write_fixture(tmp_path / "f.parquet", ["b-2", "a-1", "c-3"])
    instances = read_instances(src)
    assert [i.instance_id for i in instances] == ["a-1", "b-2", "c-3"]
    assert not hasattr(instances[0], "hints_text")


def test_ensure_parquet_downloads_and_verifies(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    src = _write_fixture(tmp_path / "src.parquet", ["b-2", "a-1", "c-3"])
    monkeypatch.setitem(
        eval.data.SPLITS, "dev", SplitSource("dev", src.as_uri(), sha256_file(src), 3)
    )
    dest = ensure_parquet("dev", root=tmp_path / "root")
    assert dest == tmp_path / "root" / "datasets" / "dev.parquet"
    assert dest.exists()
    assert sha256_file(dest) == sha256_file(src)


def test_ensure_parquet_bad_sha_raises(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    src = _write_fixture(tmp_path / "src.parquet", ["b-2", "a-1", "c-3"])
    monkeypatch.setitem(eval.data.SPLITS, "dev", SplitSource("dev", src.as_uri(), "0" * 64, 3))
    with pytest.raises(DataIntegrityError):
        ensure_parquet("dev", root=tmp_path / "root")
    dest = tmp_path / "root" / "datasets" / "dev.parquet"
    assert not dest.exists()
    assert not dest.with_name(dest.name + ".part").exists()


def test_dev25_ids_rule() -> None:
    assert dev25_ids(["a", "b", "c"], k=2) == ["c", "b"]


def test_load_split_unknown_raises() -> None:
    with pytest.raises(ValueError):
        load_split("lite")
