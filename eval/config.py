from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SplitSource:
    name: str
    url: str
    sha256: str
    rows: int


SPLITS: dict[str, SplitSource] = {
    "test": SplitSource(
        name="test",
        url="https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified/resolve/"
        "c104f840cc67f8b6eec6f759ebc8b2693d585d4a/data/test-00000-of-00001.parquet",
        sha256="a45b1fe4e2f0c8390b2b2938ac83e92ed5979000856808f3679c07812e9e6dcd",
        rows=500,
    ),
    "dev": SplitSource(
        name="dev",
        url="https://huggingface.co/datasets/princeton-nlp/SWE-bench/resolve/"
        "e48e2bd1e9fecd5bbd641e9414ac59da9f2e69f6/data/dev-00000-of-00001.parquet",
        sha256="d758d54540aa4140d0274ed0cc93b8288aa6f323c3c603e2557e7666a47fc41b",
        rows=225,
    ),
}
SPLIT_NAMES: tuple[str, ...] = ("test", "dev", "dev25")
DEV25_SIZE = 25
BUDGETS: tuple[int, ...] = (50, 100, 200)
PRIMARY_METRIC = "line_recall@100"
HARNESS_BUDGET = 200
INSTANCE_TIMEOUT_S = 600
MAX_SPANS = 500
BOOTSTRAP_RESAMPLES = 10_000
BOOTSTRAP_SEED = 20261117
FIELDS: tuple[str, ...] = ("instance_id", "repo", "base_commit", "patch", "problem_statement")


def data_root() -> Path:
    """$FERRET_DATA if set and non-empty, else ~/.cache/ferret-data. Not created here."""
    value = os.environ.get("FERRET_DATA", "").strip()
    return Path(value) if value else Path.home() / ".cache" / "ferret-data"
