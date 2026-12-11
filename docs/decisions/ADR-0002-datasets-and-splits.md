# ADR-0002: test = SWE-bench Verified (500); dev = SWE-bench dev (225)

Status: accepted (2026-11-28)

**Context.** The user asked for SWE-bench Verified. OpenAI stopped evaluating on it in
Feb 2026 (flawed tests, contamination) [R:claims C6]. Ferret scores retrieval against the
gold *patch*, not the tests, so flawed tests do not affect it; contamination affects only
pretrained embedders. Lite test overlaps Verified on 93 instances; SWE-bench dev has zero
instance and zero repo overlap with Verified [R:datasets].

**Decision.** `test` = `princeton-nlp/SWE-bench_Verified@c104f840…` (identical content to
the `SWE-bench/` copy on the fields we use, and readable by pyarrow). `dev` =
`princeton-nlp/SWE-bench@e48e2bd1…` split `dev`. `dev25` = 25-instance smoke subset by
sha256 order. A contamination robustness check on SWE-bench-Live is deferred (human_in_loop.md OD-7).

**Rejected.**
- SWE-bench Lite as test: overlaps Verified and has no human validation.
- SWE-bench Pro as test: partly private, larger repos, not what the user asked; listed as future work.
- Loc-Bench as dev: shares 6 repos (incl. django) with Verified [R:datasets].
- ContextBench: its gold is lines *read* by agents, not lines *edited*; different question.
- Tuning on Lite test or the 274-instance LocAgent subset: 93/84 instances overlap Verified.

**Consequences.** Dev repos (pvlib, pydicom, sqlfluff, astroid, pyvista, marshmallow) are
smaller than django; S3-06 latency on django is measured separately.
