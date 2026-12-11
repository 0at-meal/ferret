# RESEARCH.md — verified landscape for Ferret (as of 2026-11-17)

Every number in this file carries a source. A number with no source is a bug: report it
under "Open decisions" in `human_in_loop.md`. Other docs cite this file as
`RESEARCH.md#<anchor>` instead of repeating sources.

Verdicts: **VERIFIED** (primary source agrees), **CORRECTED** (true only in a narrower or
different form, given), **UNVERIFIED** (no primary source found; not used as a fact).

Source shorthand used below:

| key | source |
|---|---|
| [SweRank] | Reddy et al., *SweRank* (ICLR 2026) https://arxiv.org/html/2505.07849v1 |
| [LocAgent] | Chen et al., *LocAgent* (ACL 2025) https://arxiv.org/html/2503.09089 |
| [Agentless] | Xia et al., *Agentless* https://arxiv.org/html/2407.01489 |
| [OrcaLoca] | Yu et al., *OrcaLoca* https://arxiv.org/html/2502.00350 |
| [CoSIL] | Jiang et al., *CoSIL* https://arxiv.org/html/2503.22424v3 |
| [ToolTrain] | Ma et al., *RepoSearcher / ToolTrain* https://arxiv.org/html/2508.03012 |
| [GraphLocator] | *GraphLocator* https://arxiv.org/html/2512.22469v1 |
| [ContextBench] | *ContextBench* https://arxiv.org/html/2602.05892 |
| [MCTS-CoT] | https://arxiv.org/html/2506.12728 |
| [SWE-bench] | Jimenez et al., *SWE-bench* https://arxiv.org/html/2310.06770 |
| [OpenAI-2026] | OpenAI, "Why we no longer evaluate SWE-bench Verified" (Feb 2026) https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/ (HTTP 403 to our fetcher; content corroborated by https://gigazine.net/gsc_news/en/20260429-swe-bench-verified) |
| [Semlith] | Semlith scorecard (Oct 2026) https://semlith.com/benchmarks ; harness https://github.com/semlith/semlith/tree/main/bench/scorecard |
| [repowise] | https://repowise.dev/blog/mcp/claude-code-codebase-indexing-mcp-options ; https://raw.githubusercontent.com/repowise-dev/repowise/main/docs/BENCHMARKS.md |
| [LOCAL] | Computed by us on 2026-11-17 from the pinned parquet files listed in [§ Datasets](#datasets) with `polars` 1.x + `unidiff`. Re-run by task S1-04; the numbers must match. |

---

## <a id="claims"></a>1. The user's claims

| # | Claim (as given) | Verdict | What is actually true | Sources |
|---|---|---|---|---|
| C1 | "Coding agents waste tokens finding code." | **CORRECTED** (directionally supported, only vendor / preprint evidence) | Cognition: agent trajectories "often spending >60% of their first turn just retrieving context" (vendor, search snippet). claude-context: −39.4% tokens at equal F1 on 30 Verified instances (vendor). SWE-Pruner: 23–54% token reduction (preprint). Counter-evidence: Sourcegraph found task reward "effectively unchanged" with better retrieval; Semlith's Opus agent scored 92% with grep alone and 92% with Semlith. Better retrieval ≠ more resolved issues. Ferret therefore claims **retrieval quality per token budget**, never "agents solve more issues". | https://cognition.com/blog/swe-grep ; https://github.com/zilliztech/claude-context/tree/master/evaluation ; https://arxiv.org/abs/2601.16746 ; https://sourcegraph.com/blog/how-to-evaluate-sourcegraph-on-your-own-codebase ; [Semlith] |
| C2 | "File-level retrieval is strong (~84% recall)." | **CORRECTED** | 84.67 is CodeRankEmbed (137M) **File Acc@5** on SWE-bench Lite-274 ([SweRank] Tab 1; [LocAgent] Tab 4). Acc@k = all gold files in top-k, not recall. The best retrieval-only small model is higher: SweRankEmbed-Small (137M) File Acc@5 **90.88**; LLM reranking reaches **97.08** (GPT-4.1 over SweRankEmbed-Large). BM25 is far lower: **61.68**. So: "file level is largely solved by small dense retrievers". | [SweRank] Tab 1, [LocAgent] Tab 4 |
| C3 | "Line-level is unsolved." | **VERIFIED (with nuance)** | Best published line-level numbers are 35–63% depending on the definition, all from LLM systems: Agentless GPT-4o 35.3% (patch edits a superset of gold lines, Lite); Agentless edit-location set contains all gold locations 50.67% at ~189 LoC; MCTS-CoT fine-tuned Qwen-72B LineHit 63.0 on Verified; ContextBench best line F1 0.376. There is **no standard line metric**. The closest precedent for a budgeted line metric is **SWE-Explore** (arXiv 2606.07297, June 2026): ranked code regions scored under a fixed line budget (line P/R/F1, nDCG under a line budget), 848 issues, 10 languages; its gold is the lines *read* by successful agent runs, not edited lines, and it reports BM25/TF-IDF "close to random" (summary; exact numbers UNVERIFIED). We found **no published retrieval-only line-level number against gold *edit* lines on SWE-bench**. Same-system drops: file 69.7 → function 52.0 → line 35.3 (Agentless GPT-4o). | [Agentless] Tab 1–2, [MCTS-CoT] Tab III, [ContextBench] Tab 2–3, https://arxiv.org/html/2606.07297 , https://huggingface.co/papers/2606.07297 |
| C4 | "No shared benchmark compares MCP code-context servers." | **CORRECTED** | Small comparisons exist. [Semlith]: 9 tools besides Semlith, retrieval-only, same issue text and base commits, **file hit@k only, SWE-bench Lite n=20**; full Verified n=500 only for Semlith vs grep. [repowise]: 6 configurations, retrieval-only file coverage, **42 ContextBench instances**. Defensible wording: "the first comparison of ≥6 open-source MCP code-context servers on the **full** SWE-bench Verified (n=500) under one retrieval-only protocol, scored at **file, function and line** level, with a public harness". | [Semlith], [repowise], https://pantheon-org.github.io/agentic-context/benchmarks/deusdata-codebase-memory-mcp/ |
| C5 | "Build a tree-sitter code graph, BM25 and a small embedding reranker, served over MCP." | **VERIFIED as feasible** | Every component exists with a permissive license and CPU wheels (see [§ Stack](#stack)). Close prior designs: LocAgent (graph + BM25 + LLM agent), SweRank (dense retriever + LLM reranker), aider repo-map (tree-sitter tags + PageRank). | [LocAgent], [SweRank], [§ Stack](#stack) |
| C6 | "Outcome: pip-installable tool + first same-benchmark comparison on SWE-bench Verified." | **CORRECTED** | (a) PyPI name `ferret-mcp` is **taken** by an unrelated MCP codebase server (https://pypi.org/project/ferret-mcp/); `ferret` and `ferret-search` are taken too. `ferret-loc` returned 404 (free) on 2026-11-17. (b) SWE-bench Verified was **deprecated by OpenAI** in Feb 2026: of the problems they audited, 59.4% had flawed tests or descriptions, and frontier models reproduced gold patches (contamination). (c) "First" must be narrowed as in C4. | https://pypi.org/pypi/ferret-mcp/json ; https://pypi.org/pypi/ferret-loc/json ; [OpenAI-2026] |
| C7 | "The eval is retrieval-only, so the budget is $0." | **VERIFIED** | Data is on Hugging Face, repos on GitHub, all baselines and Ferret run on CPU; no LLM calls. Embedding full corpora is the only heavy step and is cached by content hash ([§ Feasibility](#feasibility)). | [LOCAL], [§ Stack](#stack) |
| C8 | "Risk: a crowded field and small file-level gains, so target line level." | **VERIFIED** | ≥16 MCP code-context servers exist ([§ MCP landscape](#mcp)); file-level headroom over SweRankEmbed-Small is ≤ 9 points (90.88 → 100). Line level has no retrieval-only baseline at all (C3). | [SweRank], [§ MCP landscape](#mcp) |

### How the idea changed (adaptations, all reflected in BRIEF.md)

1. **Metric moves to budgeted line level.** Primary metric = Line Recall@100 (gold lines covered within the first 100 returned lines). File/function metrics are secondary and reported with the published Acc@k definition so they are comparable to [SweRank]/[LocAgent].
2. **Verified stays the test set, with eyes open.** Verified's flaws are in its *tests*; Ferret scores against the gold *patch*, which is unaffected. Contamination matters only through pretrained embedders (Ferret's optional reranker and baselines B2/B3); Ferret tunes only on a disjoint dev set with **zero repo overlap** ([§ Datasets](#datasets)). A SWE-bench-Live robustness run is deferred (human_in_loop.md OD-7).
3. **Novelty claim narrowed** to "full Verified, ≥6 servers, file+function+line, public harness" (C4).
4. **Package renamed** to `ferret-loc` (import `ferret_loc`, CLI `ferret-loc`).
5. **No "agents solve more issues" claim** (C1 counter-evidence).

---

## <a id="sota"></a>2. State of the art (numbers used as baselines and targets)

Definitions. **Acc@k** ([SweRank], [LocAgent]) = share of instances where *all* gold locations are in the top-k. **Lite-274** = SWE-bench Lite minus instances that edit no existing function. **R@k** ([ToolTrain]) = fraction of gold items in the top-k. **REC/PRE** ([GraphLocator]) = per-issue set recall / precision.

| Dataset | Level | Metric | Method (LLM?) | Value | Source |
|---|---|---|---|---|---|
| Lite-274 | File | Acc@1/3/5 | **BM25** (no) | 38.69 / 51.82 / 61.68 | [LocAgent] Tab 4 |
| Lite-274 | File | Acc@1/3/5 | Jina-Code-v2 161M (no) | 43.43 / 71.17 / 80.29 | [LocAgent] Tab 4 |
| Lite-274 | File | Acc@1/3/5 | CodeRankEmbed 137M (no) | 52.55 / 77.74 / 84.67 | [SweRank] Tab 1 |
| Lite-274 | File | Acc@1/3/5 | **SweRankEmbed-Small 137M** (no) | 66.42 / 86.50 / 90.88 | [SweRank] Tab 1 |
| Lite-274 | File | Acc@5 | LocAgent + Claude-3.5 (yes) | 94.16 | [LocAgent] Tab 4 |
| Lite-274 | File | Acc@1/5 | GPT-4.1 rerank of SweRankEmbed-Large (yes) | 82.12 / 97.08 | [SweRank] Tab 1 |
| Lite-274 | Function | Acc@5 / Acc@10 | **BM25** (no) | 31.75 / 36.86 | [LocAgent] Tab 4 |
| Lite-274 | Function | Acc@10 | Jina-Code-v2 / CodeRankEmbed (no) | 52.19 / 58.76 | [LocAgent] Tab 4 |
| Lite-274 | Function | Acc@10 | **SweRankEmbed-Small** / -Large 7B (no) | 74.45 / 82.12 | [SweRank] Tab 1 |
| Lite-274 | Function | Acc@10 | LocAgent + Claude-3.5 (yes) | 77.37 | [LocAgent] Tab 4 |
| Lite-274 | Function | Acc@5 / Acc@10 | SweRankLLM-Large 32B rerank (yes) | 81.39 / 88.69 | [SweRank] Tab 1 |
| Verified-500 | File | R@1 / R@5 | CoSIL + Claude-3.7 (yes) | 70.69 / 89.13 | [ToolTrain] Tab 2 |
| Verified-500 | Function | R@5 | RepoSearcher ToolTrain-32B / CoSIL Claude-3.7 (yes) | 68.55 / 66.38 | [ToolTrain] Tab 2 |
| Lite-300 | Line | patch edits ⊇ all gold lines | Agentless GPT-4o (yes) | 35.3 (fn 52.0, file 69.7) | [Agentless] Tab 1 |
| Lite-300 | Line | edit-location set ⊇ all gold locations | Agentless (yes) | 50.67 at ~189 LoC; 56.33 at 342 LoC | [Agentless] Tab 2 |
| Verified | Line | LineHit (±3 lines, definition ambiguous) | fine-tuned Qwen2.5-72B (yes) | 63.0 (file 81.8, fn 68.0) | [MCTS-CoT] Tab III |
| ContextBench 1,136 | Line | span-overlap recall / precision / F1 | best agents (yes) | R 0.606 / P 0.529 / F1 0.376 (different systems) | [ContextBench] Tab 2–3 |
| SWE-bench full test | File | BM25 oracle-file recall @ 13k/27k/50k tokens | BM25 (no) | 29.58 / 44.41 / 51.06 | [SWE-bench] Tab 3 |

Known inconsistencies: CodeRankEmbed Loc-Bench function Acc@10 is 47.86 in [SweRank] Tab 2 but 43.39 in [LocAgent] Tab 7; SweRank run by [GraphLocator] gets function REC 56.50 vs its own Acc@10 82.12 (different protocol). **Conclusion: published numbers drift between papers; Ferret re-runs every baseline itself under one protocol** and quotes the table above only as context.

**We found no published retrieval-only (no-LLM) line-level number against gold edit lines on any SWE-bench split** (searched: Agentless, OrcaLoca, CoSIL, LocAgent, SweRank, GraphLocator, ToolTrain, ContextBench, MCTS-CoT, SWE-Explore — the last uses agent-read lines on its own 848-issue set). Ferret's S1 BM25 line number will be, to our knowledge, the first on Verified; BRIEF phrases this as "we found no …".

---

## <a id="datasets"></a>3. Datasets (pinned)

| Role in Ferret | HF id @ revision | Split: rows | File sha256 (parquet) | License | Gold labels |
|---|---|---|---|---|---|
| **test** | `princeton-nlp/SWE-bench_Verified` @ `c104f840cc67f8b6eec6f759ebc8b2693d585d4a` | test: 500 | `a45b1fe4e2f0c8390b2b2938ac83e92ed5979000856808f3679c07812e9e6dcd` | card declares none; SWE-bench code MIT | derive from `patch` |
| **dev** | `princeton-nlp/SWE-bench` @ `e48e2bd1e9fecd5bbd641e9414ac59da9f2e69f6` | dev: 225 | `d758d54540aa4140d0274ed0cc93b8288aa6f323c3c603e2557e7666a47fc41b` | none declared | derive from `patch` |
| reference only | `princeton-nlp/SWE-bench` @ same | test: 2294 | `db4f70ef735b3162c74801ddcdf8d7bae8d704193788c6d844f898c20b571cbb` | none declared | — |
| reference only | `princeton-nlp/SWE-bench_Lite` @ `6ec7bb89b9342f664a54a6e0a6ea6501d3437cc2` | test: 300, dev: 23 | `7a21f37b8bc179c7db5beeb14e88ac538ba283455c776e6b2535bbfb6e3551b4` (test) | none declared | derive |
| deferred (OD-7) | `SWE-bench-Live/SWE-bench-Live` @ `babb27e4…` | lite: 300 | — | MIT | derive |
| not used | `SWE-bench/SWE-bench_Verified` @ `78f471bf655a3137b2e8a75af1501690ec009ec3` | test: 500 | — | — | identical instance ids, base_commit, patch, problem_statement on 500/500 rows; local pyarrow fails to read it ("Repetition level histogram size mismatch"), so we pin the princeton copy |
| not used | `czlll/Loc-Bench_V1` @ `c44cf3b74e07ca642cec841b471a9939907c12a7` | test: 560 | — | none declared | `edit_functions` (function level) |
| not used | `Contextbench/ContextBench` @ `c2855792…` | 1,136 + verified 500 | — | not stated | human line spans `gold_context` |

Sources: https://huggingface.co/api/datasets/princeton-nlp/SWE-bench_Verified ; https://huggingface.co/api/datasets/princeton-nlp/SWE-bench ; https://huggingface.co/api/datasets/princeton-nlp/SWE-bench_Lite ; https://huggingface.co/api/datasets/SWE-bench/SWE-bench_Verified ; https://huggingface.co/api/datasets/czlll/Loc-Bench_V1 ; https://huggingface.co/api/datasets/SWE-bench-Live/SWE-bench-Live ; SWE-bench code license https://raw.githubusercontent.com/SWE-bench/SWE-bench/main/LICENSE ; sha256 values [LOCAL].

**Verified facts [LOCAL]:** 500 rows; columns `repo, instance_id, base_commit, patch, test_patch, problem_statement, hints_text, created_at, version, FAIL_TO_PASS, PASS_TO_PASS, environment_setup_commit, difficulty`; repos: django 231, sympy 75, sphinx 44, matplotlib 34, scikit-learn 32, astropy 22, xarray 22, pytest 19, pylint 10, requests 8, seaborn 2, flask 1; **499 distinct base commits** (django-15268 and django-15278 share one).

**Gold patch shape [LOCAL]:** 623 files; 429/500 instances (86%) touch one file; hunks/instance mean 2.44, median 1, max 45 (1,219 hunks); change groups (maximal runs of `-`/`+` lines) 1,599, of which **518 (32.4%) are pure insertions**; **100 instances (20%) remove no line at all**; removed lines/instance mean 4.39, median 2, p90 10, max 89; 1 new file, 0 deleted files, 1 non-`.py` file; no patch contains `\r`. Consequence: the pure-insertion rule in `docs/EVAL.md` decides a fifth of the benchmark.

**dev facts [LOCAL]:** 225 rows from 6 repos (pvlib-python 63, pydicom 56, sqlfluff 50, astroid 31, pyvista 16, marshmallow 9), 215 distinct base commits; **0 instance and 0 repo overlap with Verified**.

**Gold counts under the EVAL.md §3 rules [LOCAL, 2026-11-28, `unidiff` 1.0.1]** ("gold files" excludes added files, hence 622 = 623 − 1 for test):

| split | instances | gold files | groups | modify | insert | removed lines | empty line gold |
|---|---|---|---|---|---|---|---|
| test | 500 | 622 | 1599 | 1081 | 518 | 2195 | 0 |
| dev | 225 | 479 | 2327 | 1740 | 587 | 5226 | 2 (`sqlfluff__sqlfluff-3330`, `pvlib__pvlib-python-807`: only added files) |

Added files: test 1 (`astropy__astropy-13398`); dev 13. Non-`.py` gold files: test 1 (`pylint-dev__pylint-4661`: `setup.cfg`), dev 0.

**dev25 [LOCAL]** (25 dev ids with the smallest sha256(id) hex, in order): pvlib__pvlib-python-1072, pvlib__pvlib-python-1707, pylint-dev__astroid-1978, pylint-dev__astroid-984, pylint-dev__astroid-1196, pyvista__pyvista-4406, marshmallow-code__marshmallow-2123, pylint-dev__astroid-1417, pydicom__pydicom-955, sqlfluff__sqlfluff-4041, pylint-dev__astroid-1616, marshmallow-code__marshmallow-1524, pvlib__pvlib-python-1616, sqlfluff__sqlfluff-3648, pylint-dev__astroid-1719, sqlfluff__sqlfluff-1625, pydicom__pydicom-916, sqlfluff__sqlfluff-2419, sqlfluff__sqlfluff-2326, pydicom__pydicom-1228, pyvista__pyvista-3750, sqlfluff__sqlfluff-2625, pylint-dev__astroid-1364, pvlib__pvlib-python-1349, pvlib__pvlib-python-1822.

**Loc-Bench_V1 overlap:** 0 instances with Verified, but 6 shared repos (django, scikit-learn, sphinx, sympy, matplotlib, pylint) (computed by the eval-protocol research subagent from the pinned parquets, 2026-11-17).

**Lite-274 overlap:** 84 of the 274 `czlll/SWE-bench_Lite` instances are in Verified (computed by the eval-protocol research subagent from the pinned parquets, 2026-11-17). Lite test ∩ Verified = 93 instances and Verified ⊂ SWE-bench test, so Lite and full test are **never** used for tuning.

---

## <a id="mcp"></a>4. MCP code-context server landscape (2026-11-17)

Class **a** = has a query → locations tool, scorable with no LLM. **b** = only navigation primitives an LLM must drive. **c** = needs a paid API / cloud by default. Stars read from GitHub on 2026-11-17.

| Server | URL | License | Stars | Local, no key? | Query tool | Returns | Class |
|---|---|---|---|---|---|---|---|
| codebase-memory-mcp | https://github.com/DeusData/codebase-memory-mcp | MIT | 48.8k | yes | `search_graph`, `search_code` | symbols / nodes | a |
| GitNexus | https://github.com/abhigyanpatwari/GitNexus | PolyForm Noncommercial | 48.6k | indexing yes | `query` | UNVERIFIED | a (probable) |
| code-review-graph | https://github.com/tirth8205/code-review-graph | MIT | 32.8k | yes (local MiniLM) | `semantic_search_nodes_tool` | nodes (+ locations) | a |
| Serena | https://github.com/oraios/serena | GPL-3.0 | 31.5k | yes | `search_for_pattern` (regex), symbol tools | symbols / regex hits | b |
| claude-context | https://github.com/zilliztech/claude-context | MIT | 12.7k | **no** by default (OpenAI key + Zilliz); Ollama option | `search_code` after `index_codebase` | file + line range | c (a with Ollama + local Milvus) |
| semble | https://github.com/MinishLab/semble | MIT | 6.4k | yes, CPU | `search(query, repo, content)` | file + line-range snippets | a |
| code-graph-rag | https://github.com/vitali87/code-graph-rag | MIT | 5.4k | no (LLM → Cypher) | UNVERIFIED | — | b/c |
| CodeGraphContext | https://github.com/CodeGraphContext/CodeGraphContext | MIT | 4.4k | yes | UNVERIFIED | symbols | b |
| mgrep | https://github.com/mixedbread-ai/mgrep | Apache-2.0 | 4.4k | no (`MXBAI_API_KEY`) | — | — | c |
| cocoindex-code | https://github.com/cocoindex-io/cocoindex-code | Apache-2.0 | 3.0k | yes with `[full]` | `search(query, limit, …)` | file + lines + score | a |
| jcodemunch-mcp | https://github.com/jgravelle/jcodemunch-mcp | non-commercial | 2.9k | yes | `search_symbols` (by name) | symbol + byte offsets | a (names only) |
| code-index-mcp | https://github.com/johnhuang316/code-index-mcp | MIT | ~1.0k | yes | `search_code_advanced` (literal/regex/fuzzy) | matches | a (keyword) |
| codanna | https://github.com/bartolli/codanna | Apache-2.0 | 762 | yes (local model) | `semantic_search_with_context(query, limit)` | file:line + symbol | a |
| ast-grep-mcp | https://github.com/ast-grep/ast-grep-mcp | MIT | 498 | yes | `find_code(pattern)` | file:start-end | b |
| probe | https://github.com/probelabs/probe | Apache-2.0 | UNVERIFIED | yes | `search`, `query`, `extract` | code blocks | a |
| Sourcegraph MCP | https://sourcegraph.com/mcp | proprietary | — | no | `keyword_search`, `nls_search` | file/line | c |

**Comparison set chosen for Ferret (ADR-0007):** class a, permissive license, CPU, no key: **semble, codebase-memory-mcp, code-review-graph, cocoindex-code, codanna, probe, code-index-mcp** (keyword arm), plus Ferret and the three non-MCP baselines B1 (BM25), B2 (CodeRankEmbed), B3 (SweRankEmbed-Small) of BRIEF §3. Excluded with reason: Serena, ast-grep-mcp, CodeGraphContext, code-graph-rag (need an LLM driver: class b); claude-context default, mgrep, Sourcegraph (paid/cloud: class c); GitNexus, jcodemunch (non-commercial licenses; not run in v0.1).

**MCP SDK facts (verified on PyPI 2026-11-17):** `mcp` latest **2.3.0** (2026-10-02, MIT). In v2, FastMCP was renamed `MCPServer` (`mcp.server.mcpserver`) and the 2026-07-28 spec revision drops the initialize handshake; latest 1.x is **1.30.0** (2026-09-07). `fastmcp` latest 4.2.0 (2026-11-13, Apache-2.0, requires Python ≥3.11). Sources: https://pypi.org/pypi/mcp/json ; https://py.sdk.modelcontextprotocol.io/migration/ ; https://modelcontextprotocol.io/specification/versioning ; https://pypi.org/pypi/fastmcp/json. Decision: pin `mcp==1.30.0` (ADR-0005). Local check [LOCAL, 2026-11-24]: a mcp 1.30.0 FastMCP stdio server + `ClientSession` negotiated protocol revision **2025-11-25**, exposed `outputSchema` and returned `structuredContent`.

**Token-waste evidence (all vendor or preprint, none peer-reviewed):** Cognition >60% of first turn on retrieval (https://cognition.com/blog/swe-grep, snippet only); Cursor +12.5% accuracy with semantic search (https://cursor.com/blog/semsearch); claude-context −39.4% tokens, F1 unchanged (link in C1); mcpbr: a code-analysis MCP server **lowered** resolution 49.8% → 42.4% on Verified (https://pypi.org/project/mcpbr/); Agent Retrieval Bench: trajectories miss every gold file on 27–35% of samples (https://arxiv.org/abs/2607.24882); SWE-Explore evaluates localisers and BM25 under a line budget, no MCP servers (https://arxiv.org/abs/2606.07297).

---

## <a id="stack"></a>5. Stack facts (versions, licenses, APIs)

Versions read from the PyPI JSON API (`https://pypi.org/pypi/<pkg>/json`) on 2026-11-17 and
2026-11-28; model facts from `https://huggingface.co/api/models/<id>` and model cards.

| package | latest | pinned | license | note / source |
|---|---|---|---|---|
| mcp | 2.3.0 (2026-10-02) | 1.30.0 (2026-09-07) | MIT | v2 renamed FastMCP → MCPServer, spec 2026-07-28; https://py.sdk.modelcontextprotocol.io/migration/ |
| tree-sitter | 0.26.1 (2026-11-09) | 0.26.1 | MIT | `Language.query()` removed in 0.26; use `Query` + `QueryCursor`; https://github.com/tree-sitter/py-tree-sitter/releases |
| tree-sitter-python | 0.25.0 (2025-09-11) | 0.25.0 | MIT | ships `TAGS_QUERY` |
| bm25s | 0.3.16 (2026-10-28) | 0.3.16 | MIT | numpy-only core; 100–500× faster than rank-bm25 per https://github.com/xhluca/bm25s README |
| numpy | 2.5.5 (needs py≥3.12) | 2.4.6 | BSD-3 | |
| networkx | 3.7 (needs py≥3.12) | 3.6.1 | BSD-3 | |
| onnxruntime | 1.32.0 (2026-11-13) | 1.32.0 | MIT | Windows wheel 16.7 MB |
| tokenizers | 0.23.3 | 0.23.3 | Apache-2.0 | Windows wheel 2.9 MB (≈20 MB with onnxruntime) |
| huggingface-hub | 2.4.0 | 0.36.2 | Apache-2.0 | transformers 4.x requires hub < 1.0 |
| torch | 2.15.0 | 2.9.1 (bench only) | BSD-style | 2.15.0 win_amd64 wheel 126.7 MB; PyPI Linux wheel pulls CUDA deps; CPU index used on Linux |
| sentence-transformers | 6.3.0 (needs transformers 5) | 5.7.0 (bench only) | Apache-2.0 | |
| transformers | 5.23.0 | 4.57.6 (bench only) | Apache-2.0 | CodeRankEmbed remote code targets 4.x; 5.x compatibility UNVERIFIED |
| pyarrow | 26.0.1 | 26.0.1 | Apache-2.0 | reads the pinned princeton Verified parquet: 500 rows [LOCAL, 2026-11-28] |
| unidiff | 1.0.1 | 1.0.1 | MIT | |
| pytest / pytest-timeout / ruff / hatchling | 9.2.0 / 2.4.0 / 0.17.5 / 1.33.0 | same | MIT | |
| pydantic | 2.14.3 (2026-11-05) | 2.14.3 | MIT | already a dependency of mcp |
| einops | 0.8.2 (2026-01-26) | 0.8.2 (bench only) | MIT | imported by CodeRankEmbed remote code |
| fastembed | 0.9.1 | not used | Apache-2.0 | pins huggingface-hub < 2.0; no CodeRankEmbed/gte-modernbert support |
| fastmcp | 4.2.0 | not used | Apache-2.0 | requires mcp ≥ 2.3 |
| tree-sitter-language-pack | 1.25.2 | not used | MIT | downloads parsers at first use |
| rank-bm25 | 0.2.2 (2022) | not used | Apache-2.0 | |
| pyserini | 2.4.0 (needs py≥3.12, Java) | not used | Apache-2.0 | |

Models (≤ ~150M, CPU) — source: model cards on Hugging Face; MTEB Code v1 numbers from
the `lightonai/LateOn-Code` card (https://huggingface.co/lightonai/LateOn-Code):

| model | params | license | ONNX in repo | remote code | code-retrieval numbers |
|---|---|---|---|---|---|
| Alibaba-NLP/gte-modernbert-base | 149M | Apache-2.0 | yes | no | MTEB Code v1 71.66; CoIR 79.31 (own card) |
| nomic-ai/CodeRankEmbed | 137M | MIT | no | yes | Lite-274 File Acc@5 84.67, Func Acc@10 58.76 [SweRank] |
| Salesforce/SweRankEmbed-Small | 137M | CC-BY-NC-4.0 | no | yes | Lite-274 Func Acc@10 74.45 [SweRank] |
| jinaai/jina-embeddings-v2-base-code | 161M | Apache-2.0 | yes | yes | Lite-274 File Acc@5 80.29 [LocAgent] |
| Qwen/Qwen3-Embedding-0.6B | 596M | Apache-2.0 | no | no | MTEB Code v1 75.42 |
| jina-code-embeddings-0.5b, jina rerankers, Reason-ModernColBERT | — | CC-BY-NC | — | — | excluded (license) |

Reusable code (licenses from GitHub, 2026-11-17): LocAgent Apache-2.0, Agentless MIT,
aider repo-map Apache-2.0, moatless-tools MIT, RepoGraph Apache-2.0, grep-ast Apache-2.0
→ ideas may be reused with attribution; **SweRank CC-BY-NC-4.0 and CoSIL (no license):
study only, no code copied.** Ferret's plan copies no third-party code.

## <a id="feasibility"></a>6. Feasibility and statistics

**CPU embedding throughput [LOCAL, REF-LAPTOP = Ryzen 5 4600H, 6 threads, 2026-11-28]:**
gte-modernbert-base via onnxruntime 1.32.0 on 512 stdlib functions (mean 622 chars),
batch 16: int8 @512 tokens **2.1 units/s** (int8 file 150.2 MB); fp32 @512 **1.9 units/s** (596.4 MB);
fp32 @256 **3.2 units/s**. Consequence: embedding all units of a repo is infeasible on this CPU, and
even reranking 50 units costs ~16–26 s on a cold cache. The dense stage is therefore
optional, applied only to the top-M candidates with a vector cache, and kept **off by
default** unless it passes S4-02's CI and latency rule (BRIEF K3). B2/B3 (embed every unit)
rely on the cross-snapshot vector cache; their runtime is an accepted cost of the baselines.
The remote-code models (B2/B3) could not be timed by the planner because the planner's
safety classifier blocked executing their remote code; this is gated by human approval (H4.1).

**Statistics.** Paired bootstrap over instances (Koehn 2004, https://aclanthology.org/W04-3250/;
Dror et al. 2018, https://aclanthology.org/P18-1128/). Paired minimum detectable effect
at α=0.05 (two-sided), power 0.8: `MDE ≈ (1.96 + 0.84)·σ_d/√n = 2.80·σ_d/√n`; with n=500,
`MDE = 0.125·σ_d`, so +5.0 points is detectable iff σ_d ≤ 0.40. For a 0/1 metric with
disagreement rate p_disc, σ_d ≈ √p_disc: p_disc 0.10 → 4.0 pts, 0.20 → 5.6 pts, 0.30 → 6.9 pts.
Single-system 95% CI half-width at p=0.4, n=500: `1.96·√(0.24/500) = ±4.3` points.

**REF-LAPTOP [LOCAL, `Get-CimInstance`, 2026-11-17]:** AMD Ryzen 5 4600H, 6 cores / 12 threads,
15.4 GB RAM, Windows 11, Python 3.11.1, uv 0.13.8.

**Disk.** D: had 29.4 GB free and C: 0.4 GB on 2026-11-17 [LOCAL]; all caches go to D:.
Bare clone sizes of the 18 repos: `[MEASURE:S1-02]` (unverified at planning time).

## <a id="tooling"></a>7. Claude Code tooling facts

From https://code.claude.com/docs/en/hooks.md, /permissions.md, /memory.md,
/remote-control.md, /terminal-config.md (fetched 2026-11-17): PreToolUse blocks with exit
code 2 (stderr shown to Claude); matcher `Edit|Write|MultiEdit|NotebookEdit|Bash|PowerShell`;
the PowerShell tool name is `PowerShell`; `$CLAUDE_PROJECT_DIR` is available to hook
commands; hook `shell` may be `"bash"`; `Edit(...)` deny rules cover Edit/Write but not
`sed -i`/`rm` (hence the Bash/PowerShell heuristic in `guard_eval.py`, tested by 16 cases in
S0-02); CLAUDE.md target < 200 lines; skills live in `.claude/skills/<name>/SKILL.md`;
mobile push requires Remote Control; terminal bell fallback via `preferredNotifChannel`.
The planner verified `guard_eval.py` on REF-LAPTOP against 10 block/allow cases plus
freeze/verify/tamper (2026-11-17).

## <a id="unverified"></a>8. Could not verify (not used as facts anywhere)

- OpenAI's Feb 2026 post directly (HTTP 403); figures via a secondary source.
- Exact line-level numbers for BLAZE, KGCompass, Meta RAG, SACL, ReLoc, BugCerberus,
  LocRefine, SWE-Fixer retriever, CodeRankLLM; SWE-Explore per-budget BM25 numbers.
- Agentless/LocAgent evaluation code details (fetches blocked); our rules are defined
  independently in EVAL.md and do not claim identity with theirs.
- MCP output schemas of most comparison servers, CodeGraphContext / code-graph-rag / kit
  tool names, probe star count — S6-02/S6-03 discover these with a fixed procedure.
- Whether CodeRankEmbed/SweRankEmbed remote code runs under transformers 4.57.6 (S4-03 checks).
- Repo clone sizes; free-GPU quotas (not needed: no GPU in the plan).
- Cognition ">60%" quote (search snippet only); SWE-Pruner 76.1% and FlowPlan figures.
