# ADR-0007: MCP comparison set = 7 class-a, permissive, keyless servers

Status: accepted (2026-11-28)

**Decision.** Compare (pinned version recorded in each `bench/servers/<name>.toml` in
S6-02): semble, codebase-memory-mcp, code-review-graph, cocoindex-code (`[full]`, local
embeddings), codanna, probe, code-index-mcp (keyword arm). Plus Ferret, B1 BM25, and the
dense baselines B2/B3 on the same instances [R:mcp].

**Query-to-tool rule.** The full `problem_statement` goes to the server's natural-language
or keyword query tool unchanged. For keyword-only tools (code-index-mcp) the adapter uses
`ferret_loc.textproc.tokenize_query`'s top 8 tokens by frequency, joined by `|` as a
regex — recorded as the "keyword arm" and labelled so in RESULTS.md.

**Result count.** If a query tool has a result-count argument, it is set to the documented
maximum, capped at 50; no other setting is changed from the README defaults.

**Excluded, with reason (stated in RESULTS.md):** Serena, ast-grep-mcp, CodeGraphContext,
code-graph-rag (class b: need an LLM to turn an issue into symbols/patterns/Cypher);
claude-context default config, mgrep, Sourcegraph (class c: paid key or cloud);
GitNexus, jcodemunch (non-commercial licenses) [R:mcp].

**Rejected alternative.** Driving class-b servers with an LLM agent: violates the $0 /
no-LLM protocol and confounds retrieval with agent skill.

**Consequences.** Ferret is a competitor in its own benchmark: RESULTS.md must say so and
publish the harness so anyone can rerun it.
