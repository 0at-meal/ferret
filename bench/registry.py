"""Name -> factory registry imported by the frozen harness (ARCHITECTURE §3.1)."""

from __future__ import annotations

from collections.abc import Callable

from bench.systems.bm25_function import BM25FunctionSystem
from bench.systems.oracle import OracleSystem
from bench.systems.random_lines import RandomLinesSystem
from eval.systems import System

SYSTEMS: dict[str, Callable[[dict], System]] = {
    "oracle": OracleSystem,  # factories are the classes themselves
    "random_lines": RandomLinesSystem,
    "bm25_function": BM25FunctionSystem,
}
