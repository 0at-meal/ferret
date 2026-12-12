# PROGRESS.md — single source of truth for "where are we"

Update rules: the agent updates this file at the end of every task (status, date,
one-line result) in the same commit as the task. Status values: `todo`, `in-progress`,
`waiting-human`, `blocked`, `done`, `skipped` (only when a task file says so).
Dates are `YYYY-MM-DD`. Numbers here must be copied from `docs/EXPERIMENTS.md`.

## Current state

- **Current stage:** 1
- **Next task:** S1-12 (needs human "approve freeze")
- **Last updated:** 2026-12-12 by S1-11

## Headline numbers (copied from EXPERIMENTS.md; empty until measured)

| system | split | line_recall@100 | file_acc@5 | func_acc@10 | EXP id |
|---|---|---|---|---|---|
| B1 BM25 | dev | 17.93 | 35.43 | 15.70 | EXP-003 |
| B1 BM25 | test | 20.79 | 45.40 | 23.20 | EXP-004 |
| Ferret (best dev config) | dev | | | | |
| Ferret final | test | | | | |

## Kill-criteria log

| id | checked in | result | decision |
|---|---|---|---|
| K1 | S1-11 | n=500, ok=500 (0 non-ok) | not triggered |
| K2 | S4-04 | | |
| K3 | S3-06, S4-04 | | |
| K4 | S6-04 | | |
| K5 | always | | |

## Task log

| task | status | date | result (one line) |
|---|---|---|---|
| S0-00 | done | 2026-12-11 | origin = https://github.com/0at-meal/ferret.git (ls-remote OK); FERRET_DATA/FERRET_CACHE/HF_HOME/UV_CACHE_DIR on D:\ferret-data; D: 32 GB free; git user set; H0.4 optional, skipped |
| S0-01 | done | 2026-12-11 | scaffold installs; 1 passed; ruff clean; imports ok; tokenizers repinned 0.22.2 (OD-10) |
| S0-02 | done | 2026-12-11 | 17 passed (16 guard characterisation + smoke); ci.yml windows/ubuntu/macos; CI run 48841643845 green on all 3 |
| S1-00 | done | 2026-12-11 | no human actions; CI green (run 48841643845, success) |
| S1-01 | done | 2026-12-11 | dev 225 / test 500 / dev25 25 (first=pvlib__pvlib-python-1072), sha256 OK; 6 unit + 1 integration passed; dev25 list matches EVAL §1 |
| S1-02 | done | 2026-12-12 | 7 passed; pvlib__pvlib-python-1072: 246 files, 0 skipped; 18 bare clones = 2.40 GB (test 1.67, dev 0.73), MEAS-S1-02 |
| S1-03 | done | 2026-12-12 | 8 passed; patch_groups/group_lines implement G1-G7 |
| S1-04 | done | 2026-12-12 | 7+1 passed; test: 500/622 files/1599 groups (1081 modify, 518 insert)/2195 removed/0 empty; dev: 225/479/2327 (1740, 587)/5226/2 empty; exact EVAL §3 match |
| S1-05 | done | 2026-12-12 | 8 passed; cover/ranked_files/instance_metrics/aggregate per EVAL §4.1-4.4 |
| S1-06 | done | 2026-12-12 | 5 passed; System protocol + load_system, registry {oracle, random_lines}; oracle resolves 3 duplicate dev queries via snapshot name (OD-13) |
| S1-07 | done | 2026-12-12 | 8 passed; dev25 oracle smoke: line_recall@200 100.00 (n 25), status_counts {ok: 25} (results/dev25/oracle__d1d9483131ef__20261212T010003) |
| S1-08 | done | 2026-12-12 | 5 passed; bootstrap_ci/paired/load_per_instance, report (oracle dev25 row) and compare CLI |
| S1-09 | done | 2026-12-12 | 5 passed; dev25 x2 status_counts {ok: 25} each, deterministic: OK (smoke, no EXP entry) |
| S1-10 | done | 2026-12-12 | 2 passed; REPORT.md has bm25_function row; dev: oracle LR@200 99.29 (EXP-001), random LR@100 0.00 (EXP-002, 1 timeout), B1 LR@100 17.93 ok 225 (EXP-003); fixed git-archive pipe drain in eval/repos.py |
| S1-11 | done | 2026-12-12 | test B1 ok 500/500, ledger 1 line; LR@100 20.79 [17.51, 24.22], file_acc@5 45.40, func_acc@10 23.20 (EXP-004); K1 not triggered |
| S1-12 | todo | | |
| S2-00 | todo | | |
| S2-01 | todo | | |
| S2-02 | todo | | |
| S2-03 | todo | | |
| S2-04 | todo | | |
| S2-05 | todo | | |
| S2-06 | todo | | |
| S2-07 | todo | | |
| S3-00 | todo | | |
| S3-01 | todo | | |
| S3-02 | todo | | |
| S3-03 | todo | | |
| S3-04 | todo | | |
| S3-05 | todo | | |
| S3-06 | todo | | |
| S4-00 | todo | | |
| S4-01 | todo | | |
| S4-02 | todo | | |
| S4-03 | todo | | |
| S4-04 | todo | | |
| S5-00 | todo | | |
| S5-01 | todo | | |
| S5-02 | todo | | |
| S6-00 | todo | | |
| S6-01 | todo | | |
| S6-02 | todo | | |
| S6-03 | todo | | |
| S6-04 | todo | | |
| S6-05 | todo | | |
| S7-00 | todo | | |
| S7-01 | todo | | |
| S7-02 | todo | | |
| S7-03 | todo | | |
| S7-04 | todo | | |
| S7-05 | todo | | |

## Measurements requested by docs (`[MEASURE:<task>]`)

| what | task | value | where logged |
|---|---|---|---|
| bare clone sizes (GB, per repo + total) | S1-02 | test 1.67 GB (MB: astropy 196, django 280, matplotlib 494, seaborn 54, flask 13, requests 14, xarray 58, pylint 45, pytest 45, scikit-learn 193, sphinx 112, sympy 209); dev 0.73 GB (MB: marshmallow 8, pvlib-python 117, pydicom 164, astroid 19, pyvista 374, sqlfluff 61); total 2.40 GB | EXPERIMENTS.md MEAS-S1-02 |
| σ_d (Ferret − B*, line_recall@100, dev) | S4-04 | | |
| gte-modernbert ONNX CPU throughput, 4 combos (units/s) | S4-01 | | |

## Blockers

(none)
