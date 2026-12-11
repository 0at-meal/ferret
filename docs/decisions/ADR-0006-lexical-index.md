# ADR-0006: `bm25s==0.3.16` over pre-tokenised units

Status: accepted (2026-11-28)

**Decision.** Ferret tokenises with its own `textproc` and passes token lists to bm25s.
Verified API on REF-LAPTOP (2026-11-24, bm25s 0.3.16, numpy 2.4.6):

```python
import bm25s

r = bm25s.BM25(k1=1.2, b=0.75)  # Lucene-style defaults
r.index([["get", "user", "name"], ["foo", "bar"]])  # list[list[str]] accepted directly
docs, scores = r.retrieve([["user", "zzz"]], k=2)  # numpy arrays, shape (1, k): indices, scores
all_scores = r.get_scores(["user", "path"])  # numpy (n_docs,)
r.save(dir_path)
r2 = bm25s.BM25.load(dir_path)
```

`k` must be ≤ number of documents: always call `retrieve(..., k=min(k, n_docs))`.
Unknown query tokens score 0 (no error).

**Rejected.** `rank-bm25` (last release 2022; bm25s README reports 100–500× faster) [R:stack]; `tantivy` (Rust
analyzer config, harder to debug); `pyserini` (Java, needs Python ≥ 3.12) [R:stack];
SQLite FTS5 (no BM25 parameter control, tokenizer limits).
