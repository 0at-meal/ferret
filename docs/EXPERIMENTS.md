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
