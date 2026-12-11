# BRIEF — Ferret: budgeted line-level code localization over MCP

**One line.** Ferret takes an issue description and a Python repository and returns the
few hundred lines most likely to need editing, ranked, with no LLM and no GPU, served to
coding agents as an MCP tool. Package name `ferret-loc` (RESEARCH.md#claims C6).

**Number convention used in every doc.** Each number is one of:
`[R:<anchor>]` = sourced in `docs/RESEARCH.md` at that anchor ·
`[CHOICE]` = a design decision, rationale given next to it ·
`[MEASURE:<task>]` = unknown today, measured by that task and logged in `docs/EXPERIMENTS.md`.

## 1. Problem (why this is worth doing)

- File-level localization is largely solved by small dense retrievers: SweRankEmbed-Small
  (137M) reaches File Acc@5 90.88 on SWE-bench Lite-274 [R:sota]. Headroom there is
  small (risk C8 [R:claims]).
- Line level is not solved: the best published line-level results are 35–63% depending on
  definition, all from LLM pipelines, and we found no retrieval-only line-level number
  against gold edit lines on SWE-bench [R:claims C3].
- Agents pay for context in tokens. A localizer that puts the gold lines inside a small,
  fixed line budget is directly useful, and it is measurable with no LLM.
- MCP code-context servers have been compared only on small samples at file level
  (n=20 Lite; 42 ContextBench instances) [R:claims C4].

## 2. Falsifiable claims

All claims are evaluated once, on the frozen protocol in `docs/EVAL.md`, on the
**test** set = SWE-bench Verified, 500 instances, pinned revision [R:datasets].

| id | claim | metric | pass condition |
|---|---|---|---|
| **H1 (primary)** | Ferret beats the strongest retrieval-only baseline at line level under a fixed budget. | Line Recall@100 (EVAL.md §4.1) | Δ = Ferret − B* ≥ **+5.0 points** absolute AND paired-bootstrap 95% CI of Δ excludes 0. B* = the baseline in B1–B3 with the highest test Line Recall@100. |
| H2 | Line focus does not cost file-level quality. | File Acc@5 (EVAL.md §4.3) | Ferret ≥ B*_file − **3.0 points**, where B*_file = best File Acc@5 among B1–B3. |
| H3 | A same-protocol comparison of MCP servers on the full test set is feasible at $0. | completion rate (EVAL.md §6) | ≥ **6** open-source MCP servers (excluding Ferret) each return a scored prediction for ≥ **95%** of the 500 instances. |
| H4 | Ferret is usable inside an agent loop on a laptop. | latency, index time (EVAL.md §4.5) | On REF-LAPTOP: p50 warm `locate` latency ≤ **2.0 s**; cold index of the `django__django-11099` snapshot ≤ **5 min**. |

Rationale for the thresholds (all `[CHOICE]`):

- **+5.0 points**: the paired minimum detectable effect at n=500, α=0.05, power 0.8 is
  MDE = 2.80·σ_d/√500 = 0.125·σ_d [R:feasibility]. +5.0 is detectable whenever the
  per-instance difference SD σ_d ≤ 0.40. σ_d is `[MEASURE:S4-04]` on dev. If it is above
  0.40, S4-04 records that H1 is under-powered; the threshold does **not** change.
- **3.0 points** non-inferiority: below the ±4.3-point single-system 95% CI half-width at
  p≈0.4, n=500 [R:feasibility], so it is a strict bar.
- **6 servers / 95%**: 7 class-a servers with permissive licenses exist [R:mcp]; 6 lets
  one fail.
- **2.0 s / 5 min**: an agent tool call that takes longer than a shell `grep` round-trip
  plus model latency loses its point; 5 min is one coffee for a one-time index.
- **Budget 100 lines** in the primary metric: about 1–1.5k tokens of context [CHOICE: assumes
  ~10–15 tokens per Python line; not measured]; it is
  above the gold size (median 2 removed lines, p90 10 per instance [R:datasets]) and
  below Agentless's ~189-LoC edit-location budget [R:sota], so it rewards precision.

REF-LAPTOP = the owner's machine: AMD Ryzen 5 4600H (6 cores / 12 threads), 15.4 GB RAM,
Windows 11, Python 3.11, no GPU used (read on 2026-11-17 with `Get-CimInstance`).

## 3. Baselines (all re-run by us under the identical protocol)

| id | system | why it is here | stage |
|---|---|---|---|
| B1 | BM25 over function units, whole-function spans in rank order (`bench/systems/bm25_function.py`) | the classic lexical floor; BM25 function Acc@10 36.86 on Lite-274 [R:sota] | S1-09 (dev), S1-11 (test) |
| B2 | CodeRankEmbed (137M) dense retrieval over all function units | 84.67 File Acc@5 on Lite-274; the source of the "~84%" claim [R:claims C2] | S4-03 (dev), S6-05 (test) |
| B3 | SweRankEmbed-Small (137M) dense retrieval over all function units | strongest published retrieval-only small model: function Acc@10 74.45 on Lite-274 [R:sota]; CC-BY-NC, eval only | S4-03 (dev), S6-05 (test) |
| M1–M7 | MCP servers: semble, codebase-memory-mcp, code-review-graph, cocoindex-code, codanna, probe, code-index-mcp | the H3 comparison set [R:mcp] | S6-02…S6-05 |

Published LLM-based numbers (LocAgent, Agentless, SweRankLLM, CoSIL) are quoted only as
context, never as a claim we beat [R:sota].

## 4. Deliverables

1. `ferret-loc` on PyPI: `pip install ferret-loc`; `ferret-loc serve` runs an MCP stdio server
   with tool `locate`. Listed in the MCP Registry.
2. A public, reproducible harness (`eval/` frozen + `bench/`) and `docs/results/RESULTS.md`
   with H1–H4 verdicts, per-repo breakdowns, and the MCP comparison.

## 5. Non-goals

- No LLM calls anywhere in Ferret or in the eval. No claim that agents *resolve* more
  issues (better retrieval ≠ more resolved issues [R:claims C1]).
- Python repositories only in v1 (all 12 test repos are Python [R:datasets]). The parser
  layer takes a language parameter so other grammars can be added later.
- No model training or fine-tuning. Only fusion weights and a few integers are tuned, on
  dev only.
- No GPU requirement, no hosted service, no web UI, no editing or patch generation.
- No class-b (LLM-driven) or class-c (paid) MCP servers in the comparison [R:mcp].

## 6. Budget

- Money: **$0** [R:claims C7]. Data from Hugging Face, code from GitHub, all compute local.
- Compute: REF-LAPTOP only. A free GPU is never required (S4-02 decides CPU feasibility).
- Disk: ≤ **25 GB** on `D:` for caches [CHOICE: D: has 29.4 GB free; C: has 0.4 GB free
  on 2026-11-17, so every cache is redirected to `D:` in S0-00].
- Test-set runs: limited by EVAL.md §7 (each system/config once; Ferret once, in S7-01).

## 7. Kill and pivot criteria

| id | when checked | condition | action |
|---|---|---|---|
| K1 | S1-11 | fewer than 495/500 test instances have non-empty line gold, or B1 has `status != "ok"` on > 5 test instances [CHOICE: ≤1% loss keeps every H1 number within 1 point of the full-set value] | stop; mark S1-11 `blocked`; the eval is fixed (still before the freeze) before Stage 2 |
| K2 | S4-04 (dev only) | after the 20-experiment dev tuning budget [CHOICE: enough for the two fixed grids in S3-05/S4-04, small enough to limit dev overfitting], Ferret dev Line Recall@100 − best dev baseline < **+2.0 points** [CHOICE: below this, a +5.0 test win is implausible] | H1 is abandoned. Pivot: ship Ferret as an open lexical+graph localizer without the H1 claim, keep H2–H4 and the comparison. Human approves the pivot (gate S5-00). |
| K3 | S3-06, S4-04 | p50 latency > 5.0 s or django cold index > 15 min after the optimisation steps in those tasks [CHOICE: 2.5× and 3× the H4 targets — beyond that H4 is out of reach] | drop the dense reranker from the default config; keep it optional |
| K4 | S6-04 | fewer than 4 MCP servers return `ok` on ≥ 20 of the 25 `dev25` instances [CHOICE: 80% pilot completion; 4 servers = the smallest comparison still worth publishing] | publish the comparison as a pilot; narrow H3 in RESULTS.md |
| K5 | always | a test-set run outside the EVAL.md §7 budget | the run is void; log it; the next allowed run is the one that counts |

## 8. Traceability

H1 → EVAL §4.1 → PLAN S1 (metric + B1), S2–S4 (system), S4-03/S6-05 (B2/B3), S7-01 (verdict).
H2 → EVAL §4.3 → PLAN S1, S7-01. H3 → EVAL §6 → PLAN S6 (S6-01…S6-05), S7-02.
H4 → EVAL §4.5 → PLAN S3-06, S4-01, S4-04, S7-01. Every task file names the claim it serves in its header.
