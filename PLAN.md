# PLAN.md — stages, tasks, exit criteria

Claims: H1–H4 and kill criteria K1–K5 are defined in `BRIEF.md`. Every stage starts with
a gate task `S<k>-00` (procedure: `human_in_loop.md` § "Gate procedure"). Tasks run
strictly in order; one task = one session = one commit. Task files: `tasks/<id>.md`.
Progress is tracked in `PROGRESS.md`.

## Stage 0 — Setup
Goal: a reproducible, tested, lint-clean empty project with working hooks and CI.

| task | title | serves |
|---|---|---|
| S0-00 | Gate: GitHub repo, env vars on D:, git identity | all |
| S0-01 | Project scaffold (pyproject, uv.lock, package skeleton, ruff, pytest) | all |
| S0-02 | Hook tests + CI workflow (3 OS) | eval freeze (ADR-0010) |

**Exit criteria:** `uv sync` succeeds on REF-LAPTOP; `uv run pytest -q` passes (≥ 14
tests); `uv run ruff check .` clean; CI green on windows-latest, ubuntu-latest,
macos-latest; `git remote -v` shows `origin`.

## Stage 1 — Walking skeleton + baseline number
Goal: the frozen harness end-to-end (data → snapshot → gold → system → metrics → report)
and the first number: B1 BM25 on dev and test.

| task | title | serves |
|---|---|---|
| S1-00 | Gate (no human actions expected) | — |
| S1-01 | `eval/data.py`: pinned download, sha256 check, instance loading, `dev25` | H1–H3 |
| S1-02 | `eval/repos.py`: bare clones + safe snapshot extraction | H1–H3 |
| S1-03 | `eval/gold.py`: change groups and gold lines from patches (G1–G7) | H1 |
| S1-04 | `eval/funcmap.py` + `eval/build_gold.py`: function gold, gold files committed | H1, H2 |
| S1-05 | `eval/metrics.py`: cover() and all metrics | H1, H2 |
| S1-06 | `eval/systems.py`, `bench/registry.py`, oracle + random systems | H1–H3 |
| S1-07 | `eval/run.py`: harness, normalisation, timeouts, ledger, resume | H1–H3 |
| S1-08 | `eval/stats.py`, `eval/report.py`, `eval/compare.py` | H1, H2 |
| S1-09 | B1 `bench/systems/bm25_function.py` + determinism check | H1 baseline |
| S1-10 | `eval/reproduce.py` + full dev runs of oracle / random / B1 | all |
| S1-11 | B1 on test (ledger) + kill check K1 | H1 baseline, K1 |
| S1-12 | Human approval + freeze `eval/` + tag `eval-frozen-v1` | ADR-0010 |

**Exit criteria:** gold counts equal EVAL §3 table exactly; oracle dev
`line_recall@200` ≥ 99.00; random dev `line_recall@100` ≤ 2.00; B1 dev and test numbers in
EXPERIMENTS.md (EXP-001…); K1 not triggered; `eval/FROZEN` exists and
`python .claude/hooks/guard_eval.py --verify` prints `eval/ frozen and intact`.

## Stage 2 — Ferret lexical core + MCP skeleton
Goal: `ferret-loc` library, CLI and MCP server returning BM25 unit spans (Ferret v0).

| task | title | serves |
|---|---|---|
| S2-00 | Gate (no human actions expected) | — |
| S2-01 | `config.py` + `textproc.py` | H1 |
| S2-02 | `scan.py` + `parsing.py` (tree-sitter units) | H1, H4 |
| S2-03 | `store.py` (sqlite parse cache by sha256) | H4 |
| S2-04 | `index.py` + `lines.pack` + `locate.py` v0 | H1 |
| S2-05 | `cli.py` + `__main__.py` | deliverable 1 |
| S2-06 | `server.py` MCP stdio server + stdio integration test | deliverable 1 |
| S2-07 | `bench/systems/ferret.py` + dev run of Ferret v0 | H1 |

**Exit criteria:** `uv run ferret-loc locate . --query "parse units"` prints ≥1 span;
MCP integration test passes; Ferret v0 dev `line_recall@100` within ±3.00 of B1 dev
(same signal, different chunking) or the difference is explained in EXPERIMENTS.md.

## Stage 3 — Issue signals, code graph, line focusing
Goal: the non-dense Ferret pipeline; first dev gain over B1 at line level.

| task | title | serves |
|---|---|---|
| S3-00 | Gate (no human actions expected) | — |
| S3-01 | `signals.py` (paths, traceback frames, identifiers) | H1 |
| S3-02 | `rank.py` with signal boosts + test-file weight | H1 |
| S3-03 | `graph.py` + personalized PageRank + RRF fusion | H1 |
| S3-04 | `lines.focus_window` (sub-unit line windows) | H1 |
| S3-05 | Dev tuning round 1 (≤ 10 experiments) | H1 |
| S3-06 | `bench/latency.py` + H4 measurement on django (K3) | H4, K3 |

**Exit criteria:** best dev config logged; Ferret dev `line_recall@100` > B1 dev (any
margin, CI reported; if not, record it in PROGRESS and continue — K2 at S4-04 decides); latency numbers logged; K3 evaluated and recorded.

## Stage 4 — Dense reranker + dense baselines
Goal: decide whether the dense reranker helps; run B2/B3 on dev; freeze Ferret's config.

| task | title | serves |
|---|---|---|
| S4-00 | Gate: approve remote-code models for B2/B3 | B2, B3 |
| S4-01 | `embed.py` OnnxEmbedder + vector cache + CPU throughput | H4 |
| S4-02 | Dense rerank stage in `rank.py` + dev on/off experiment | H1 |
| S4-03 | B2/B3 `bench/systems/dense.py` + dev runs | H1 baselines |
| S4-04 | Final dev tuning (total ≤ 20 experiments) + K2 + freeze `bench/configs/ferret_final.toml` | H1, K2, K3 |

**Exit criteria:** B2 and B3 dev numbers logged; `ferret_final.toml` committed; K2
decision recorded in PROGRESS.md; σ_d of Ferret−B* on dev logged.

## Stage 5 — Ship-ready tool
Goal: a product a stranger can install and use from Claude Code.

| task | title | serves |
|---|---|---|
| S5-00 | Gate: pivot approval only if K2 triggered | K2 |
| S5-01 | MCP-vs-library parity on dev25 + Claude Code setup doc | deliverable 1 |
| S5-02 | README, wheel build, clean-venv install test, CI build job | deliverable 1 |

**Exit criteria:** parity test passes (identical spans); `uv build` produces a wheel that
installs in a fresh venv and `ferret-loc version` prints `0.1.0`; CI green on 3 OS.

## Stage 6 — MCP server comparison (H3)
Goal: the same-protocol comparison on full test.

| task | title | serves |
|---|---|---|
| S6-00 | Gate: install Node.js + Rust, approve third-party servers, keep laptop awake | H3 |
| S6-01 | `bench/mcp_adapter.py` generic stdio adapter (tested on Ferret's server) | H3 |
| S6-02 | Server configs + parsers: semble, codebase-memory-mcp, code-review-graph, cocoindex-code | H3 |
| S6-03 | Server configs + parsers: codanna, probe, code-index-mcp | H3 |
| S6-04 | Pilot on dev25 for all servers (K4) | H3, K4 |
| S6-05 | Test runs: B2, B3 and every working MCP server (ledger, resumable) | H1 baselines, H3 |

**Exit criteria:** every server has a test run or a logged failure reason; H3 completion
rates computed; B* (best of B1–B3 on test `line_recall@100`) identified.

## Stage 7 — Final evaluation and ship
Goal: the one Ferret test run, honest results, public release.

| task | title | serves |
|---|---|---|
| S7-00 | Gate: approve final run; PyPI + GitHub environment setup | all |
| S7-01 | Ferret final test run + H1/H2/H4 verdicts | H1, H2, H4 |
| S7-02 | `docs/results/RESULTS.md` | all |
| S7-03 | Release v0.1.0 to PyPI via trusted publishing | deliverable 1 |
| S7-04 | MCP Registry listing | deliverable 1 |
| S7-05 | Reproduce check from a fresh clone + final checklist | deliverable 2 |

**Exit criteria (= project done):** `pip install ferret-loc==0.1.0` works in a fresh venv;
the server is listed at `https://registry.modelcontextprotocol.io/v0.1/servers?search=ferret-loc`;
RESULTS.md states a verdict for each of H1–H4 with CIs; `eval.reproduce --split dev25`
from a fresh clone matches the committed dev25 numbers within 0.01.
