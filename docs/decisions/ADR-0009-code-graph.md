# ADR-0009: networkx 3.6.1 graph + personalized PageRank

Status: accepted (2026-11-28)

**Context.** Graph expansion from lexical seeds is what LocAgent (graph + agent) and aider
repo-map (tags + PageRank) use [R:stack]. Ferret needs it without an LLM.

**Decision.** Nodes = unit indices. Directed edges with weights:
- `contains` class → method, weight 1.0, and reverse `member_of` weight 0.5;
- `calls` caller unit → every unit whose `defines` contains the callee name; if a name
  has > 5 definitions, skip it (too ambiguous); weight `1 / n_defs`;
- `imports` module unit of file A → module unit(s) of file B when A imports B's module, weight 0.5.

Propagation: `networkx.pagerank(G, alpha=cfg.graph_alpha, personalization=seeds,
weight="weight")` where seeds = normalised BM25 (boosted) scores of the top 50 units.
Unit names are matched as plain identifiers (no type inference).

**Rejected.** rustworkx (faster, less familiar API — only if S3-06 shows networkx is the
bottleneck); stack-graphs / SCIP (archived or heavy indexers); jedi resolution (slow).
