# ARCHITECTURE.md — Ferret (`ferret-loc`)

Binding for all tasks. If a task and this file disagree, this file wins and you log the
conflict under "Open decisions" in `human_in_loop.md`. Decisions with alternatives are in
`docs/decisions/ADR-*.md`. Number tags: see BRIEF.md "Number convention".

## 1. Repository layout (final state)

```
ferret/                         # git root
├─ pyproject.toml               # one project, src layout, dependency groups (§2)
├─ uv.lock                      # committed
├─ README.md  BRIEF.md  PLAN.md  PROGRESS.md  CLAUDE.md  human_in_loop.md
├─ server.json                  # MCP Registry manifest (S7-04)
├─ src/ferret_loc/              # THE PRODUCT (pip install ferret-loc)
│  ├─ __init__.py               # __version__ = "0.1.0"; re-exports Locator, LocateResult, Span
│  ├─ config.py   textproc.py   scan.py   parsing.py   store.py   index.py
│  ├─ signals.py  graph.py      embed.py  rank.py      lines.py   locate.py
│  ├─ server.py   cli.py        __main__.py
├─ eval/                        # FROZEN after S1-12 (hook-enforced)
│  ├─ __init__.py  config.py  data.py  repos.py  gold.py  funcmap.py  build_gold.py
│  ├─ systems.py   run.py     metrics.py  stats.py  report.py  compare.py  reproduce.py
│  ├─ data/gold_test.jsonl  data/gold_dev.jsonl  data/splits.json
│  ├─ tests/                    # unit tests of the harness (fast, offline)
│  └─ FROZEN                    # sha256 manifest, created by S1-12
├─ bench/                       # systems under test + MCP adapters (NOT frozen)
│  ├─ __init__.py  registry.py  reproduce.toml  latency.py  mcp_adapter.py  parsers.py
│  ├─ tune.py  parity.py  capture.py  embed_speed.py  per_repo.py
│  ├─ configs/*.toml             # system configs (oracle_dev, ferret_final, b2_..., tune_r1/...)
│  ├─ systems/ oracle.py random_lines.py bm25_function.py dense.py ferret.py
│  └─ servers/<name>.toml        # one MCP server config per file
├─ tests/unit/  tests/integration/  tests/fixtures/
├─ results/                     # run outputs; test_ledger.jsonl committed
├─ docs/  tasks/  .claude/  .github/workflows/
```

Rules: `src/ferret_loc` never imports `eval` or `bench`. `eval` imports only stdlib, its
pinned deps, and `bench.registry` (one function, §3.1). `bench` may import both.

## 2. Pinned environment

Python **3.11** (`requires-python = ">=3.11,<3.14"`; REF-LAPTOP has 3.11.1). All pins are
exact (`==`). Versions read from `https://pypi.org/pypi/<pkg>/json` on 2026-11-17/28
[R:stack]. Pinned **below** latest on purpose: numpy (2.5.x needs py≥3.12), networkx
(3.7 needs py≥3.12), and the `bench` trio torch/sentence-transformers/transformers plus
huggingface-hub (kept on the transformers-4.x line, see ADR-0008).

| group | package | pin | license | why |
|---|---|---|---|---|
| runtime | `mcp` | 1.30.0 | MIT | MCP server + client (ADR-0005); verified stdio round-trip on REF-LAPTOP |
| runtime | `pydantic` | 2.14.3 | MIT | tool I/O models (mcp already depends on it) |
| runtime | `tree-sitter` | 0.26.1 | MIT | parser runtime (ADR-0004) |
| runtime | `tree-sitter-python` | 0.25.0 | MIT | Python grammar wheel |
| runtime | `bm25s` | 0.3.16 | MIT | lexical index (ADR-0006) |
| runtime | `numpy` | 2.4.6 | BSD-3 | arrays (2.5 needs py≥3.12) |
| runtime | `networkx` | 3.6.1 | BSD-3 | code graph + PageRank (ADR-0009; 3.7 needs py≥3.12) |
| runtime | `onnxruntime` | 1.32.0 | MIT | CPU embedding inference (ADR-0008) |
| runtime | `tokenizers` | 0.22.2 | Apache-2.0 | model tokenizer (0.23.3 was unsatisfiable with bench `transformers==4.57.6`, which needs `<=0.23.0`; 0.23.0 final was never released. See OD-10) |
| runtime | `huggingface-hub` | 0.36.2 | Apache-2.0 | model download at a pinned revision (`hf_hub_download(repo_id, filename, revision=)`); <1.0 because transformers 4.57.x requires it |
| eval | `pyarrow` | 26.0.1 | Apache-2.0 | read the parquet files |
| eval | `unidiff` | 1.0.1 | MIT | parse gold patches |
| bench | `torch` | 2.9.1 | BSD-style | baselines B2/B3 only (never a runtime dep) |
| bench | `sentence-transformers` | 5.7.0 | Apache-2.0 | baselines B2/B3 only; last 5.x, compatible with transformers 4.x |
| bench | `transformers` | 4.57.6 | Apache-2.0 | baselines B2/B3 only; CodeRankEmbed remote code targets transformers 4.x (5.x compatibility UNVERIFIED [R:stack]) |
| bench | `einops` | 0.8.2 | MIT | needed by CodeRankEmbed remote code |
| dev | `pytest` | 9.2.0 | MIT | tests |
| dev | `pytest-timeout` | 2.4.0 | MIT | per-test timeout |
| dev | `ruff` | 0.17.5 | MIT | lint + format |
| build | `hatchling` | 1.33.0 | MIT | build backend |
| tool | `uv` | ≥0.13.8 (REF-LAPTOP: 0.13.8) | MIT/Apache | env + lock |

Dependency groups in `pyproject.toml`: `[project.dependencies]` = runtime;
`[dependency-groups]` `dev`, `eval`, `bench`. Default `uv sync` installs runtime + dev +
eval (`[tool.uv] default-groups = ["dev", "eval"]`). `bench` is installed only with
`uv sync --group bench` (Stage 4+). Linux CI installs torch from the CPU index
(`[[tool.uv.index]] name="pytorch-cpu" url="https://download.pytorch.org/whl/cpu"
explicit=true` + `[tool.uv.sources] torch = { index = "pytorch-cpu", marker =
"sys_platform == 'linux'" }`) because the PyPI Linux wheel pulls CUDA [R:stack].

Models (pinned revisions, read from `https://huggingface.co/api/models/<id>` on 2026-11-28):

| use | model id | revision | file | license |
|---|---|---|---|---|
| Ferret reranker (optional) | `Alibaba-NLP/gte-modernbert-base` | `e7f32e3c00f91d699e8c43b53106206bcc72bb22` | `onnx/model.onnx` or `onnx/model_int8.onnx` (picked by the S4-01 speed rule) + `tokenizer.json` | Apache-2.0 |
| B2 baseline | `nomic-ai/CodeRankEmbed` | `3c4b60807d71f79b43f3c4363786d9493691f8b1` | sentence-transformers, `trust_remote_code=True` | MIT |
| B3 baseline | `Salesforce/SweRankEmbed-Small` | `745d2a06103a66d3cfa600aa52fc0d3523010daa` | sentence-transformers, `trust_remote_code=True` | **CC-BY-NC-4.0** (eval only, never shipped) |

Environment variables: `FERRET_DATA` (eval data root, §EVAL 1), `FERRET_CACHE` (Ferret
index/embedding cache, default `~/.cache/ferret-loc`), `HF_HOME` (set to
`$FERRET_DATA/hf` on REF-LAPTOP), `UV_CACHE_DIR` (`D:\ferret-data\uv-cache` on REF-LAPTOP).
Console encoding: every CLI entry point calls `sys.stdout.reconfigure(encoding="utf-8")`
and `sys.stderr.reconfigure(encoding="utf-8")` first (Windows cp1252 crashes on `∩`, `→`).

## 3. Interfaces (exact signatures)

### 3.1 Evaluation boundary (`eval/systems.py`, frozen)

```python
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class PredSpan:
    path: str  # repo-relative POSIX path (harness normalises)
    start: int  # 1-based inclusive
    end: int  # 1-based inclusive
    score: float = 0.0


class System(Protocol):
    name: str

    def prepare(self, repo_dir: Path) -> None: ...  # index the snapshot
    def locate(self, query: str, budget_lines: int) -> list[PredSpan]: ...  # ranked
    def close(self) -> None: ...  # free resources


# bench/registry.py (NOT frozen) must provide exactly:
# SYSTEMS: dict[str, Callable[[dict], System]]   # name -> factory(config_dict)
```

`eval/run.py` calls `factory(config)` once per run, then per instance `prepare` →
`locate(query, budget_lines=200)`; `close()` at the end. `config` = parsed TOML of
`--config` or `{}`.

### 3.2 Gold and metrics (`eval/gold.py`, `eval/funcmap.py`, `eval/metrics.py`)

```python
@dataclass(frozen=True)
class Group:  path: str; kind: str; lines: tuple[int, ...]        # kind: "modify"|"insert"

@dataclass(frozen=True)
class Gold:
    instance_id: str; repo: str; base_commit: str
    files: tuple[str, ...]; lines: dict[str, tuple[int, ...]]
    groups: tuple[Group, ...]; functions: tuple[str, ...]; excluded_files: tuple[str, ...]

def read_lines(data: bytes) -> list[bytes]                       # EVAL §2.4 rule
def derive_gold(instance_id: str, repo: str, base_commit: str, patch: str,
                get_source: Callable[[str], bytes | None]) -> Gold   # EVAL §3 G1–G9; base-commit bytes per path
def scope_table(path: str, source: bytes) -> list[tuple[str, int, int]]  # (id, start, end)
def innermost_id(table, path: str, line: int) -> str
def insert_function_id(table, path: str, p: int) -> str          # G9 insert rule
def cover(spans: list[PredSpan], budget: int) -> list[tuple[str, int]]
def instance_metrics(spans, functions: list[str], gold: Gold) -> dict[str, float | None]  # None = not in denominator
```

Metric keys (exact strings, used in `summary.json`, EXPERIMENTS.md and RESULTS.md):
`line_recall@50`, `line_recall@100`, `line_recall@200`, `line_precision@100`,
`all_groups@100`, `file_acc@1`, `file_acc@3`, `file_acc@5`, `file_recall@5`,
`func_acc@5`, `func_acc@10`, `func_recall@10`.

### 3.3 Ferret library API (`src/ferret_loc`)

```python
# config.py
@dataclass(frozen=True)
class FerretConfig:
    bm25_top_k: int = 200            # units kept from BM25            [CHOICE, tuned S3/S4]
    bm25_k1: float = 1.2; bm25_b: float = 0.75                         # [CHOICE: Lucene defaults]
    test_file_weight: float = 0.5    # score multiplier for test files [CHOICE, tuned]
    signal_path_boost: float = 2.0   # file named in the issue          [CHOICE, tuned]
    signal_trace_boost: float = 3.0  # unit in a traceback frame        [CHOICE, tuned]
    signal_ident_boost: float = 1.5  # unit defines an issue identifier [CHOICE, tuned]
    graph_enabled: bool = True; graph_alpha: float = 0.85; graph_weight: float = 0.3
    dense_enabled: bool = False; dense_top_m: int = 50; dense_weight: float = 0.5
    rrf_k: int = 60                  # reciprocal-rank-fusion constant  [CHOICE: Cormack et al. default]
    window_max_lines: int = 30       # max lines per returned span      [CHOICE, tuned]
    window_min_lines: int = 3
    max_file_bytes: int = 1_000_000   # [CHOICE] skip generated/minified giants
    # All defaults above are [CHOICE] starting values (graph_alpha 0.85 = networkx PageRank
    # default; dense values per ADR-0008); S3-05/S4-04 tune them on dev and S4-04 writes the
    # final values back here.
    exclude_dirs: tuple[str, ...] = (".git", ".hg", ".svn", "node_modules", ".venv", "venv",
        "env", "build", "dist", "__pycache__", ".tox", ".nox", ".mypy_cache", ".pytest_cache",
        "site-packages", ".eggs")
def load_config(path: Path | None) -> FerretConfig      # TOML table [ferret]; unknown key -> ValueError

# textproc.py
def split_identifier(token: str) -> list[str]           # "getHTTPResponse_code" -> ["get","http","response","code"]
def tokenize_code(text: str) -> list[str]               # identifiers split + lowercased + original lowercased compound kept, stopwords removed
def tokenize_query(text: str) -> list[str]              # same pipeline + English stopwords
STOPWORDS: frozenset[str]

# scan.py
@dataclass(frozen=True)
class SourceFile: path: str; abspath: Path; sha256: str; size: int
def scan_repo(root: Path, cfg: FerretConfig) -> list[SourceFile]  # *.py only, sorted by path

# parsing.py
@dataclass(frozen=True)
class Unit:
    unit_id: str      # "<path>::<qualname>" or "<path>::<module>#<k>"
    path: str; kind: str   # "function" | "class" | "module"
    qualname: str; start_line: int; end_line: int   # 1-based inclusive, decorators included
    defines: tuple[str, ...]      # names defined (function/class name)
    calls: tuple[str, ...]        # callee identifiers (from tags query reference.call)
    imports: tuple[str, ...]      # dotted modules / names imported in the unit
@dataclass(frozen=True)
class ParsedFile: path: str; n_lines: int; units: tuple[Unit, ...]; has_error: bool
def parse_python(path: str, source: bytes) -> ParsedFile

# store.py  (sqlite cache: parse results keyed by file sha256; embeddings keyed by text sha256)
class Store:
    def __init__(self, db_path: Path) -> None: ...
    def get_parsed(self, sha256: str) -> ParsedFile | None: ...
    def put_parsed(self, sha256: str, parsed: ParsedFile) -> None: ...
    def get_vectors(self, model_key: str, text_hashes: list[str]) -> dict[str, "np.ndarray"]: ...
    def put_vectors(self, model_key: str, items: dict[str, "np.ndarray"]) -> None: ...
    def close(self) -> None: ...

# index.py
@dataclass
class RepoIndex:
    root: Path; files: dict[str, ParsedFile]; units: list[Unit]
    unit_tokens: list[list[str]]; bm25: "bm25s.BM25"; graph: "networkx.DiGraph"
    def unit_text(self, i: int) -> str: ...
def build_index(root: Path, cfg: FerretConfig, store: Store) -> RepoIndex

# signals.py
@dataclass(frozen=True)
class IssueSignals:
    paths: tuple[str, ...]                       # path-like strings mentioned
    frames: tuple[tuple[str, int, str], ...]     # (path, line, function) from tracebacks
    identifiers: tuple[str, ...]                 # code-like tokens (backticks, code blocks, CamelCase, snake_case, dotted)
def extract_signals(text: str) -> IssueSignals

# graph.py
def build_graph(units: list[Unit]) -> "networkx.DiGraph"   # nodes = unit index ints
def propagate(graph, seeds: dict[int, float], alpha: float) -> dict[int, float]  # personalized PageRank

# embed.py
class Embedder(Protocol):
    model_key: str
    def encode(self, texts: list[str], is_query: bool) -> "np.ndarray": ...  # (n, d) float32, L2-normalised
class OnnxEmbedder:
    def __init__(self, model_id: str, revision: str, onnx_file: str = "onnx/model.onnx",
                 max_tokens: int = 256, threads: int = 6,   # threads = REF-LAPTOP physical cores
                 cache_dir: Path | None = None) -> None: ...   # onnx_file default finalised by S4-01
def cached_encode(embedder: Embedder, store: Store, texts: list[str]) -> "np.ndarray"

# rank.py
@dataclass(frozen=True)
class Candidate: unit: int; score: float; reasons: tuple[str, ...]
def rank_units(index: RepoIndex, query: str, signals: IssueSignals, cfg: FerretConfig,
               embedder: Embedder | None, store: Store | None) -> list[Candidate]

# lines.py
def focus_window(index: RepoIndex, unit: int, query_tokens: list[str], cfg: FerretConfig) -> tuple[int, int]
def pack(spans: list["Span"], budget_lines: int) -> list["Span"]   # truncates to budget, merges overlaps

# locate.py  (public)
class Span(BaseModel):            # pydantic
    path: str; start_line: int; end_line: int; score: float
    symbol: str | None = None; kind: str = "function"; reasons: list[str] = []
    code: str | None = None
class LocateResult(BaseModel):
    repo: str; query_chars: int; spans: list[Span]; total_lines: int
    index_ms: int; query_ms: int; ferret_version: str
class Locator:
    def __init__(self, root: Path, cfg: FerretConfig | None = None, cache_dir: Path | None = None) -> None: ...
    def index(self) -> int: ...                         # returns number of units; idempotent
    def locate(self, query: str, budget_lines: int = 100, max_spans: int = 30,
               include_code: bool = False) -> LocateResult: ...
    def close(self) -> None: ...
```

### 3.4 MCP surface (`src/ferret_loc/server.py`, mcp 1.30.0 `FastMCP`)

Server name `ferret-loc`. Transport stdio. All logging to **stderr** (stdout carries the
protocol; a stray `print` corrupts it in mcp 1.x).

| tool | parameters | returns |
|---|---|---|
| `locate` | `query: str`, `repo_path: str \| None = None`, `max_lines: int = 100`, `max_spans: int = 30`, `include_code: bool = True` [CHOICE: 100 = the primary budget; 30 spans ≈ 3 lines min each] | `LocateResult` (structured output) |
| `index_repo` | `repo_path: str \| None = None` | `IndexStatus(repo: str, units: int, files: int, index_ms: int)` |

`repo_path=None` → the `--repo` argument of `ferret-loc serve`, else the server's cwd.
One `Locator` per resolved root is kept in memory; files changed since the last call are
re-parsed (sha256 compare) before answering.

CLI (`ferret-loc`, argparse): `index PATH`, `locate PATH (--query TEXT | --query-file FILE)
[--budget 100] [--max-spans 30] [--json] [--code]`, `serve [--repo PATH]`, `version`.

## 4. Data flow of `Locator.locate`

```
issue text ──► extract_signals ──────────────┐
          └──► tokenize_query ─► BM25 top-K ─┼─► boosts ─► graph PPR ─► [dense rerank top-M] ─► RRF fusion
                                             │
RepoIndex (units, tokens, bm25, graph) ──────┘
ranked units ─► focus_window per unit (≤ window_max_lines) ─► Span list ─► pack(budget) ─► LocateResult
```

Rank fusion (exact): each stage `s` yields a ranked unit list; fused score
`F(u) = Σ_s w_s / (rrf_k + rank_s(u))` with `w_bm25 = 1.0`, `w_graph = graph_weight`,
`w_dense = dense_weight`; boosts multiply the BM25 score *before* BM25 ranking; ties →
smaller `unit_id` string first (determinism).

## 5. Performance design (H4)

- Parse cache keyed by file sha256 in `Store` → snapshots of the same repo re-parse only
  changed files (django: 231 test instances on 230 distinct base commits share most files [R:datasets]).
- BM25 rebuild per snapshot from cached tokens (bm25s is 100–500× faster than rank-bm25 [R:stack]; django timing `[MEASURE:S3-06]`).
- Dense: only the top `dense_top_m` units per query are embedded; vectors cached by text
  sha256 → repeated units across snapshots are free. CPU throughput `[MEASURE:S4-01]`.

## 6. Error handling

- Unparseable file → `ParsedFile(has_error=True)` with tree-sitter's partial units; never raise.
- File > `max_file_bytes` or non-UTF-8 → skipped (bytes decoded with `errors="replace"` for tokens only).
- `locate` on an empty repo → `LocateResult(spans=[])`.
- MCP tool errors → raise `ValueError` with a one-line message (FastMCP returns `isError`).

## 7. Non-functional

Cross-platform (Windows 11, Ubuntu, macOS) in CI. No network at query time; the only
network access is the one-time model download (pinned revision) when `dense_enabled`.
Deterministic output for identical input.
