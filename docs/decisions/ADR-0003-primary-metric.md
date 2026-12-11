# ADR-0003: Primary metric = Line Recall@100 (budgeted)

Status: accepted (2026-11-28)

**Context.** No standard line-level metric exists; published definitions differ
(superset-of-gold, ±3-line hit, span-overlap P/R) [R:claims C3]. Unbudgeted recall is
gamed by returning whole files. SWE-Explore (2026) scores ranked regions under a fixed
line budget, the closest precedent [R:claims C3]. Gold is small: median 2 removed lines,
p90 10 per instance; 32.4% of change groups are pure insertions [R:datasets].

**Decision.** `line_recall@100` over gold edit lines, with insertion groups anchored to
the two flanking base lines (EVAL §3 G6). Secondary: LR@50/200, LP@100, AllGroups@100,
File/Func Acc@k with the LocAgent "all gold in top-k" definition.

**Rejected.**
- Exact-match hunk localisation: brittle (one-line offsets score 0).
- ±k-line tolerance windows (MCTS-CoT LineHit): ambiguous in the source paper.
- Token budget instead of a line budget: tokenizer-dependent, harder to reproduce; lines are tokenizer-free.
- Anchoring insertions to the enclosing function: turns line metrics into function metrics for 20% of instances.

**Consequences.** Systems must emit line spans. File-only MCP servers are scored with
whole-file spans (EVAL §6), which is their real output.
