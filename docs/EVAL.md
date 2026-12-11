# EVAL.md — frozen evaluation protocol

Status: **binding**. Implemented in `eval/` during Stage 1 and frozen by task S1-12
(`eval/FROZEN` + hook). After the freeze, this file and `eval/` change only through a
human-approved entry in `human_in_loop.md` → "Protocol amendments" (none expected).

Claims served: H1 (§4.1), H2 (§4.3), H3 (§6), H4 (§4.5) from `BRIEF.md`.

## 1. Data (pinned)

All facts in this section: `docs/RESEARCH.md#datasets`.

| split name | source | rows | parquet URL (pinned revision) | sha256 of the parquet file |
|---|---|---|---|---|
| `test` | `princeton-nlp/SWE-bench_Verified`, split `test` | 500 | `https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified/resolve/c104f840cc67f8b6eec6f759ebc8b2693d585d4a/data/test-00000-of-00001.parquet` | `a45b1fe4e2f0c8390b2b2938ac83e92ed5979000856808f3679c07812e9e6dcd` |
| `dev` | `princeton-nlp/SWE-bench`, split `dev` | 225 | `https://huggingface.co/datasets/princeton-nlp/SWE-bench/resolve/e48e2bd1e9fecd5bbd641e9414ac59da9f2e69f6/data/dev-00000-of-00001.parquet` | `d758d54540aa4140d0274ed0cc93b8288aa6f323c3c603e2557e7666a47fc41b` |
| `dev25` | the 25 `dev` instance ids with the smallest `sha256(instance_id.encode("utf-8")).hexdigest()` | 25 | (derived from `dev`) | — |

- `dev` and `test` share **no instance and no repository** [R:datasets]. All tuning,
  debugging and ablations use `dev` / `dev25`. `test` is *scored* only as in §7; downloading
  it, deriving its gold and materialising its snapshots score nothing and are allowed.
- Fields used: `instance_id`, `repo`, `base_commit`, `patch`, `problem_statement`.
  Never read `hints_text`, `test_patch`, `FAIL_TO_PASS`, `PASS_TO_PASS` (they leak the fix).
- Download: plain HTTPS GET of the URL above (no token), then verify sha256; on mismatch
  abort with `DataIntegrityError`. Cache path: `$FERRET_DATA/datasets/<split>.parquet`.
- `$FERRET_DATA` = environment variable; default `~/.cache/ferret-data`. On REF-LAPTOP it
  is `D:\ferret-data` (set in S0-00 because C: has 0.4 GB free).
- First 25 `dev25` ids, in order (S1-04 asserts this exact list):
  `pvlib__pvlib-python-1072, pvlib__pvlib-python-1707, pylint-dev__astroid-1978,
  pylint-dev__astroid-984, pylint-dev__astroid-1196, pyvista__pyvista-4406,
  marshmallow-code__marshmallow-2123, pylint-dev__astroid-1417, pydicom__pydicom-955,
  sqlfluff__sqlfluff-4041, pylint-dev__astroid-1616, marshmallow-code__marshmallow-1524,
  pvlib__pvlib-python-1616, sqlfluff__sqlfluff-3648, pylint-dev__astroid-1719,
  sqlfluff__sqlfluff-1625, pydicom__pydicom-916, sqlfluff__sqlfluff-2419,
  sqlfluff__sqlfluff-2326, pydicom__pydicom-1228, pyvista__pyvista-3750,
  sqlfluff__sqlfluff-2625, pylint-dev__astroid-1364, pvlib__pvlib-python-1349,
  pvlib__pvlib-python-1822` [R:datasets, LOCAL].

## 2. Repository snapshots

1. One **full bare clone** per repo (no `--filter`; a blob-less clone makes `git archive`
   fetch blobs one by one): `git clone --bare https://github.com/<repo>.git
   $FERRET_DATA/repos/<owner>__<name>.git`. Clone sizes: `[MEASURE:S1-02]`.
2. Per instance, materialise `base_commit` with
   `git -c core.autocrlf=false -c core.eol=lf -C <bare> archive --format=tar <base_commit>`
   and extract the tar stream in Python (`tarfile`, mode `r|`) into
   `$FERRET_DATA/snapshots/<instance_id>/`:
   - write file bytes **unchanged** (binary mode; no newline translation);
   - skip symlinks and hard links (`member.issym() or member.islnk()`);
   - skip any member whose path has a component that is invalid on Windows: contains one
     of `<>:"|?*` or a control character, ends with `.` or space, or whose stem (case-
     insensitive) is `CON, PRN, AUX, NUL, COM1–COM9, LPT1–LPT9`. Skip on **all** OSes so
     snapshots are identical everywhere. Record skipped paths in the run log;
   - reject members with absolute paths or `..` (raise `UnsafeArchiveError`).
3. The snapshot is deleted after the instance is scored unless `--keep-snapshots`.
4. **Line numbering rule (used by gold, harness and every system):** a file's lines are
   `content.split(b"\n")`; if the content ends with `b"\n"` the final empty element is
   dropped. Line numbers are 1-based. `N(file)` = number of lines. A `b"\r"` stays part of
   the line it is on. (No gold patch contains `\r` [R:datasets].)

## 3. Ground truth (derived once, committed as `eval/data/gold_<split>.jsonl`)

Parse `patch` with `unidiff.PatchSet(patch)`. For each patched file `f`:

| case | rule |
|---|---|
| **G1 added file** (`f.is_added_file`) | excluded from every gold set; its path is listed in `excluded_files` |
| **G2 removed file** (`f.is_removed_file`) | file gold only (none occur in `test`) |
| **G3 file gold** | `f.source_file` without the leading `a/` for every non-added file, sorted |
| **G4 change group** | inside each hunk, a maximal run of consecutive lines that are `is_added` or `is_removed`. Each group gets `kind = "modify"` if it contains ≥1 removed line, else `kind = "insert"` |
| **G5 modify group lines** | the `source_line_no` of every removed line in the group |
| **G6 insert group lines** | let `p` = `source_line_no` of the last line *before* the group in the hunk that has a `source_line_no` (context or removed); if none, `p = hunk.source_start − 1`. Gold lines = `{p, p+1} ∩ [1, N(f)]` (N read from the snapshot) |
| **G7 instance line gold** | `G` = union over groups of `(path, line)` pairs |
| **G8 function ids** | from `eval/funcmap.py` using Python `ast` on the base file (never Ferret code): scopes are `FunctionDef`, `AsyncFunctionDef`, `ClassDef`; scope span = `min(decorator linenos ∪ {lineno})` .. `end_lineno`; qualname = names of enclosing scopes joined by `.`; id = `"<path>::<qualname>"`; a line in no scope → `"<path>::<module>"`; a file `ast` cannot parse, or a non-`.py` file → every line maps to `"<path>::<module>"` |
| **G9 function gold** | modify group: innermost id of each gold line. Insert group: the deepest scope that contains **both** `p` and `p+1` (so a method inserted between two methods maps to the class); if no scope contains both → `"<path>::<module>"`. Instance function gold = sorted union |
| **G10 never used** | `test_patch` (tests are never gold) |

Committed record per instance (one JSON object per line, keys sorted):

```json
{"instance_id": "...", "repo": "owner/name", "base_commit": "<sha>",
 "files": ["a/b.py"], "lines": {"a/b.py": [10, 11]},
 "groups": [{"path": "a/b.py", "kind": "modify", "lines": [10, 11]}],
 "functions": ["a/b.py::Foo.bar"], "excluded_files": []}
```

Expected counts (computed with these rules from the pinned files; S1-04 must reproduce
them exactly) [R:datasets, LOCAL]:

| split | instances | gold files | groups | modify | insert | removed lines | instances with empty line gold |
|---|---|---|---|---|---|---|---|
| test | 500 | 622 | 1599 | 1081 | 518 | 2195 | 0 |
| dev | 225 | 479 | 2327 | 1740 | 587 | 5226 | 2 (`sqlfluff__sqlfluff-3330`, `pvlib__pvlib-python-807`) |

Test has 1 added file (`astropy__astropy-13398`, excluded by G1) and 1 non-`.py` gold
file (`pylint-dev__pylint-4661`: `setup.cfg`).

## 4. Metrics

Inputs per instance: the system's ranked span list `S = [(path, start, end, score), …]`
after harness normalisation (§5.4) and the gold record. All metrics are macro-averaged
over the instances in the metric's denominator and reported ×100 with 2 decimals.
A failed or timed-out instance has `S = []` and scores 0; it is **never** dropped.

Expansion rule `cover(S, B)`: walk spans in list order; within a span walk lines
`start..end` ascending; add each `(path, line)` not yet present; stop when `B` pairs are
present. (Scores are ignored; order is what counts. Duplicate lines cost nothing.)

### 4.1 Primary: Line Recall@100 (H1)
`LR@B = |cover(S,B) ∩ G| / |G|`, with **B = 100**. Denominator: instances with `|G| > 0`
(test: 500, dev: 223).

### 4.2 Secondary line metrics
- `LR@50`, `LR@200` (budget sensitivity).
- `LP@100 = |cover(S,100) ∩ G| / max(1, |cover(S,100)|)` (precision).
- `AllGroups@100` = 1 if every group has ≥1 of its lines in `cover(S,100)`, else 0. This is
  the line analogue of "all gold locations found" in [R:sota] Agentless / LocAgent.

### 4.3 File metrics (H2)
`files(S)` = distinct paths in span order. `FileAcc@k` = 1 if gold files ⊆ first k of
`files(S)`; `FileRecall@k` = |gold ∩ first k| / |gold|. k ∈ {1, 3, 5}. Denominator:
instances with ≥1 gold file (all). Acc@k follows the "all gold in top-k" definition of
[R:sota] so values are comparable in kind (not in data) to LocAgent/SweRank tables.

### 4.4 Function metrics
`functions(S)` = for each span in order, for each line `start..end` ascending, the G8
innermost id of that line, appended if new (computed by the harness while the snapshot
exists). `FuncAcc@k` = 1 if gold functions ⊆ first k; `FuncRecall@k` likewise; k ∈ {5, 10}.
Denominator: instances with ≥1 gold function.

### 4.5 Cost metrics (H4)
- `index_s`: wall seconds of `System.prepare(repo_dir)`; `query_s`: wall seconds of
  `System.locate(...)`. Report p50 / p95 over instances.
- `returned_lines`: total lines in `S` before budget truncation (context size an agent
  would receive if it took everything).
- H4 latency is measured by `bench/latency.py` (S3-06, final in S7-01), not by the harness: warm query =
  second and later `locate` calls on an already indexed repo; cold index = first
  `prepare` on the django snapshot of `django__django-11099` with an empty cache.

## 5. Harness protocol (`eval/run.py`)

1. Load split, gold, and the system named by `--system` from `bench.registry.SYSTEMS`
   (interface: `docs/ARCHITECTURE.md` §3.1). A config file may be passed with
   `--config`; its sha256 (first 12 hex) is the `config_id`.
2. For each instance in `instance_id` order: materialise snapshot (§2) → `prepare(repo_dir)`
   → `locate(query=problem_statement, budget_lines=200)` → normalise → write prediction →
   delete snapshot. The system receives **only** the snapshot directory and the problem
   statement.
3. Time limit: if `prepare + locate` wall time > **600 s** the prediction is replaced by
   `S = []`, `status = "timeout"` [CHOICE: 10 min/instance bounds a 500-instance run at
   ~3.5 days worst case and is generous for CPU indexing]. This total governs; per-call
   timeouts inside adapters (e.g. `call_timeout_s`) are only guards. Exceptions → `status = "error"`,
   `S = []`, traceback saved.
4. **Normalisation** of each returned span: path → repo-relative POSIX (strip the snapshot
   prefix if absolute, `\` → `/`, strip leading `./`); drop spans whose file does not
   exist in the snapshot; clip `start, end` to `[1, N(file)]`; drop spans with
   `start > end` after clipping; keep the first **500** spans.
5. Output folder `results/<split>/<system>__<config_id>__<UTC yyyymmddTHHMMSS>/` with
   `predictions.jsonl` (spans + derived `files[:20]` + `functions[:50]` + timings + status),
   `per_instance.jsonl` (`instance_id`, `status`, every metric value or null),
   `summary.json` (all §4 metrics ×100 + key `status_counts`, e.g. `{"ok": 224, "error": 1}`),
   `run.json` (git commit, command, versions, machine info), `log.txt` (one line per
   instance: id, status, skipped snapshot paths, first line of any error).
6. Determinism: systems must be deterministic given the same snapshot and query; the
   harness runs `dev25` twice in S1-09 and asserts identical predictions for B1.

## 6. MCP comparison protocol (H3)

- Each server is driven through the official `mcp` client (stdio) by
  `bench/mcp_adapter.py` (not frozen). Index step = the server's documented index tool or
  CLI; query = the full `problem_statement` passed to the server's query tool; result
  parsed into spans by a per-server parser with a recorded fixture test.
- Servers whose query tool returns file paths only get spans `(path, 1, N(path))` (whole
  file) — this is their real output and the budget makes it costly.
- Configuration: defaults from each server's README at a pinned version; no tuning. Two fixed
  exceptions (ADR-0007): (a) a result-count argument, if the tool has one, is set to the
  documented maximum but at most 50; (b) keyword-only tools (code-index-mcp) receive the
  "keyword arm" query `"|".join(top8)` (the 8 most frequent `tokenize_query` tokens of the
  problem statement) instead of the full text, labelled as such in results.
- Protocol constants in this file (budgets 50/100/200, k values, 500 spans, harness budget
  200, 10,000 resamples, seed, `files[:20]`, `functions[:50]`) are [CHOICE] definitions.
- **Completion** for H3 = share of the 500 test instances with `status = "ok"`.
- The comparison table reports every §4 metric per server plus completion rate and p50
  `index_s` / `query_s`.

## 7. Test-set budget (enforced by `eval/run.py`)

- `results/test_ledger.jsonl` (committed) gets one line per test run:
  `{"system", "config_id", "run_id", "git_commit", "utc"}`.
- `eval.run --split test` **refuses** (exit 3) if the ledger already has the same
  `(system, config_id)`.
- Ferret configurations may enter the ledger **once in total**, in task S7-01. Every
  baseline and MCP server: once per `(system, config_id)`.
- `--reproduce` writes to `results/reproduce/` and ignores/does not touch the ledger;
  only tasks S1-10 (dev25 smoke), S7-05 and third parties use it. Reproduced numbers are never the cited ones.

## 8. Statistics (`eval/stats.py`)

- Per-system 95% CI: percentile bootstrap over instances, 10,000 resamples,
  `numpy.random.default_rng(20261117)`.
- Paired comparison `A − B` on the same instances: same bootstrap on per-instance
  differences; report mean Δ, 95% CI, and `σ_d` (population SD of the differences).
  "A beats B" ⇔ the CI lower bound > 0. MDE context: `MDE ≈ 2.80·σ_d/√n` [R:feasibility].

## 9. Reproduce command

```
uv run python -m eval.reproduce --split test
```

Runs, in order, every system listed in `bench/reproduce.toml` with `--reproduce`, then
writes `results/reproduce/REPORT.md` with the §4 table and §8 CIs. Prerequisites: S0
setup, `git`, network for the first data/repo download, ≈`[MEASURE:S1-02]` GB disk.
Smoke version (≈ minutes): `uv run python -m eval.reproduce --split dev25`.
