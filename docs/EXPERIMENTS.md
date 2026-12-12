# EXPERIMENTS.md — append-only experiment log

Rules (enforced by review, see CLAUDE.md):

1. **Append only.** Never edit or delete an earlier entry. Corrections are new entries
   that reference the old id.
2. **One entry per run** that produces a number you will look at. Unlogged numbers do
   not exist and may not be quoted in README, the report or PROGRESS.md.
3. **Split discipline.** Runs on `dev` are free, except that Ferret tuning is capped at 20
   experiments (BRIEF K2; S3-05, S4-02 and S4-04 count them). Runs on `test` (SWE-bench Verified) follow
   `docs/EVAL.md` §7: one ledger entry per (system, config_id), Ferret exactly once (S7-01).
   Every `test` entry says `TEST (ledger line <k>)`.
4. Numbers are copied **verbatim** from `results/<run_id>/summary.json`, never retyped
   from memory. Include the run_id so anyone can open the file.
5. A result is "better" only if the paired-bootstrap 95% CI of the difference (from
   `uv run python -m eval.compare`) excludes 0. Otherwise write "no detectable change".

## Entry template (copy everything between the lines)

---
### EXP-<nnn>: <short title>
- **Date:** YYYY-MM-DD
- **Task:** S<k>-<nn>
- **Hypothesis:** <one sentence: "changing X will raise/lower metric M on dev because Y">
- **Split:** dev | dev25 | test (ledger line k)
- **System / config:** `<system name>` with `<config file path>` at git commit `<short sha>`
- **Command:** `<exact command that was run>`
- **run_id:** `<results/ folder name>`
- **Results** (copy from `results/<run_id>/summary.json`):

  | metric | value | 95% CI |
  |---|---|---|
  | line_recall@100 (primary) | | |
  | line_recall@200 | | |
  | func_recall@10 | | |
  | file_recall@5 | | |
  | file_acc@5 | | |
  | p50 index_s / query_s (seconds) | | |

- **Compared with:** EXP-<mmm> — Δ primary = <value> (95% CI <lo>, <hi>) from `eval.compare`
- **Verdict:** confirmed | refuted | no detectable change
- **Decision:** <what we do next because of this result>
---

## Log

<!-- First real entries: EXP-001 oracle dev, EXP-002 random dev, EXP-003 B1 dev (S1-10); EXP-004 B1 test (S1-11). -->

---
### MEAS-S1-02: bare clone sizes (measurement, no metric)
- **Date:** 2026-12-12
- **Task:** S1-02
- **Hypothesis:** n/a (measurement for `[MEASURE:S1-02]` in docs/EVAL.md §2 and §9)
- **Split:** n/a (repos of `test` and `dev`)
- **System / config:** none
- **Command:** `uv run python -m eval.repos --split test --clone-all` and `uv run python -m eval.repos --split dev --clone-all`
- **run_id:** n/a (stdout of the two commands; MB = 2^20 bytes, GB = 2^30 bytes, sum of file sizes under each bare dir)
- **Results:**

  | split | repo sizes (MB) | total |
  |---|---|---|
  | test | astropy/astropy 196, django/django 280, matplotlib/matplotlib 494, mwaskom/seaborn 54, pallets/flask 13, psf/requests 14, pydata/xarray 58, pylint-dev/pylint 45, pytest-dev/pytest 45, scikit-learn/scikit-learn 193, sphinx-doc/sphinx 112, sympy/sympy 209 | 1.67 GB |
  | dev | marshmallow-code/marshmallow 8, pvlib/pvlib-python 117, pydicom/pydicom 164, pylint-dev/astroid 19, pyvista/pyvista 374, sqlfluff/sqlfluff 61 | 0.73 GB |
  | all | 18 repos | 2.40 GB |

- **Compared with:** n/a
- **Verdict:** n/a
- **Decision:** disk is not a constraint (D: had 32 GB free at S0-00). Not numbered EXP-nnn: tasks S1-10…S3-05 fix EXP-001…EXP-018 to specific runs (OD-12).
---

---
### EXP-001: oracle on dev (scorer check)
- **Date:** 2026-12-12
- **Task:** S1-10
- **Hypothesis:** oracle reaches ~100 at budget 200 → scorer is correct
- **Split:** dev
- **System / config:** `oracle` with `bench/configs/oracle_dev.toml` at git commit `ee53a8b` (run.json); the run was resumed with `--resume` after the `eval/repos.py` pipe-drain fix of S1-10 (committed with S1-10); systems and scorer unchanged
- **Command:** `uv run python -m eval.run --split dev --system oracle --config bench/configs/oracle_dev.toml` (then `--resume results/dev/oracle__d1d9483131ef__20261212T044448`)
- **run_id:** `oracle__d1d9483131ef__20261212T044448`
- **Results** (copy from `results/dev/oracle__d1d9483131ef__20261212T044448/summary.json`; CIs from `uv run python -m eval.report`):

  | metric | value | 95% CI |
  |---|---|---|
  | line_recall@100 (primary) | 98.00 | [96.50, 99.25] |
  | line_recall@200 | 99.29 | [98.53, 99.86] |
  | func_recall@10 | 94.14 | [91.96, 96.15] |
  | file_recall@5 | 98.36 | [96.99, 99.45] |
  | file_acc@5 | 95.96 | [93.27, 98.21] |
  | p50 index_s / query_s (seconds) | 0.0 / 0.0001 | - |

- **Compared with:** n/a (sanity system). status_counts {"ok": 225}; n = 223 for every metric (the 2 empty-gold instances only add files).
- **Verdict:** confirmed
- **Decision:** scorer accepted: all 6 instances with line_recall@200 < 1.0 have > 200 gold lines (pvlib-1033: 238, pvlib-1666: 280, pvlib-823: 210, pyvista-3675: 263, sqlfluff-3700: 259, sqlfluff-5170: 527). Oracle disambiguates 3 duplicate dev problem statements via the snapshot name (OD-13).
---

---
### EXP-002: random 10-line windows on dev (floor)
- **Date:** 2026-12-12
- **Task:** S1-10
- **Hypothesis:** random is near 0 → metric is not trivially gamed
- **Split:** dev
- **System / config:** `random_lines` (default config, seed 0) at git commit `ee53a8b` (run.json); the run was resumed with `--resume` after the `eval/repos.py` pipe-drain fix of S1-10 (committed with S1-10); systems and scorer unchanged
- **Command:** `uv run python -m eval.run --split dev --system random_lines` (then `--resume results/dev/random_lines__default__20261212T044529`)
- **run_id:** `random_lines__default__20261212T044529`
- **Results** (copy from `results/dev/random_lines__default__20261212T044529/summary.json`; CIs from `uv run python -m eval.report`):

  | metric | value | 95% CI |
  |---|---|---|
  | line_recall@100 (primary) | 0.00 | [0.00, 0.00] |
  | line_recall@200 | 0.37 | [0.02, 1.02] |
  | func_recall@10 | 0.26 | [0.02, 0.58] |
  | file_recall@5 | 3.52 | [1.68, 5.71] |
  | file_acc@5 | 1.79 | [0.45, 3.59] |
  | p50 index_s / query_s (seconds) | 0.8242 / 0.0001 | - |

- **Compared with:** n/a (sanity system). status_counts {"ok": 224, "timeout": 1}: `pydicom__pydicom-1458` had index_s 939.79 s (a one-off machine stall during an idle period of the session; every other instance ≤ 2.55 s, and B1 indexed the same snapshot in 4.57 s). Scored 0 per EVAL §5.3, not dropped.
- **Verdict:** confirmed
- **Decision:** metric is not trivially gamed (line_recall@100 = 0.00 ≤ 2.00).
---

---
### EXP-003: B1 BM25 function baseline on dev
- **Date:** 2026-12-12
- **Task:** S1-10
- **Hypothesis:** BM25 baseline level (B1 floor that Ferret must beat on dev)
- **Split:** dev
- **System / config:** `bm25_function` (default config) at git commit `ee53a8b` (run.json); the run was resumed with `--resume` after the `eval/repos.py` pipe-drain fix of S1-10 (committed with S1-10); systems and scorer unchanged
- **Command:** `uv run python -m eval.run --split dev --system bm25_function` (then `--resume results/dev/bm25_function__default__20261212T044536`)
- **run_id:** `bm25_function__default__20261212T044536`
- **Results** (copy from `results/dev/bm25_function__default__20261212T044536/summary.json`; CIs from `uv run python -m eval.report`):

  | metric | value | 95% CI |
  |---|---|---|
  | line_recall@100 (primary) | 17.93 | [13.80, 22.38] |
  | line_recall@200 | 24.52 | [19.87, 29.37] |
  | func_recall@10 | 24.17 | [19.61, 28.97] |
  | file_recall@5 | 46.46 | [40.80, 52.06] |
  | file_acc@5 | 35.43 | [29.15, 41.70] |
  | p50 index_s / query_s (seconds) | 1.8745 / 0.0025 | - |

- **Compared with:** EXP-002 (random) — Δ primary = +17.93 (95% CI 13.80, 22.38), σ_d = 0.325, n = 223 from `eval.compare`. status_counts {"ok": 225}.
- **Verdict:** confirmed (B1 level measured: line_recall@100 = 17.93 on dev)
- **Decision:** B1 is the dev baseline for Stage 2+ comparisons; B1 test slot next (S1-11, K1 check).
---

---
### EXP-004: TEST: B1 slot — B1 BM25 function baseline on test
- **Date:** 2026-12-12
- **Task:** S1-11
- **Hypothesis:** BM25 baseline level on SWE-bench Verified (B1 test number for H1) and K1 check (≥ 495/500 instances scored, ≤ 5 non-ok)
- **Split:** TEST (ledger line 1)
- **System / config:** `bm25_function` (default config, config_id `default`) at git commit `e33308e` (run.json)
- **Command:** `uv run python -m eval.run --split test --system bm25_function` (single run, not resumed)
- **run_id:** `bm25_function__default__20261212T054018`
- **Results** (copy from `results/test/bm25_function__default__20261212T054018/summary.json`; CIs from `uv run python -m eval.report`):

  | metric | value | 95% CI |
  |---|---|---|
  | line_recall@100 (primary) | 20.79 | [17.51, 24.22] |
  | line_recall@200 | 28.86 | [25.14, 32.57] |
  | func_recall@10 | 27.41 | [23.77, 31.01] |
  | file_recall@5 | 48.26 | [43.92, 52.46] |
  | file_acc@5 | 45.40 | [41.00, 49.80] |
  | p50 index_s / query_s (seconds) | 19.1761 / 0.0265 | - |

- **Compared with:** n/a (first test number; no paired comparison until S7-01). status_counts {"ok": 500}; n = 500 for every metric; func_acc@10 = 23.20 [19.60, 26.80].
- **Verdict:** confirmed (B1 test level measured: line_recall@100 = 20.79)
- **Decision:** K1 not triggered (n = 500 ≥ 495, ok = 500, 0 non-ok ≤ 5). B1's test ledger slot is consumed (ledger line 1). Stage 1 complete; eval freeze (S1-12) next, after the human's "approve freeze".
---
