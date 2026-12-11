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
