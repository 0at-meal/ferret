# ADR-0008: Reranker = gte-modernbert-base ONNX on onnxruntime; baselines via sentence-transformers

Status: accepted (2026-11-28)

**Context.** Candidates ≤ ~150M params, permissive, CPU [R:stack]:
- `Alibaba-NLP/gte-modernbert-base` (149M, Apache-2.0, ONNX files in the repo, no remote
  code, no prefix, CLS pooling; MTEB Code v1 71.66 per the LateOn-Code card).
- `nomic-ai/CodeRankEmbed` (137M, MIT; needs `trust_remote_code`; no ONNX; File Acc@5
  84.67 on Lite-274).
- `Salesforce/SweRankEmbed-Small` (137M, **CC-BY-NC-4.0**; Func Acc@10 74.45 on Lite-274).

**Decision.**
1. Ferret's optional reranker (`dense_enabled`) = gte-modernbert-base at revision
   `e7f32e3c…`, ONNX file and truncation chosen by S4-01's fixed speed rule (fastest of
   `onnx/model.onnx` / `onnx/model_int8.onnx` at 256 tokens; planner measured fp32@256 fastest,
   3.2 units/s [R:feasibility]), run with `onnxruntime==1.32.0` + `tokenizers==0.23.3`
   (≈20 MB of wheels vs ≈127 MB+ for torch) [R:stack]. Inputs `input_ids`,
   `attention_mask` (int64); output 0 = last hidden state; embedding = row 0 (CLS),
   L2-normalised. Query and document use the same encoder, no prefix.
2. Baselines B2/B3 run with `sentence-transformers==5.7.0` + `transformers==4.57.6` +
   `torch==2.9.1` (the transformers-4.x line, because the models' remote code was written
   for transformers 4.x; 5.x compatibility is UNVERIFIED [R:stack]) in the
   `bench` group with `trust_remote_code=True` **at the pinned revision only**, after the
   human approves remote code in gate S4-00. Query prompt: the model's stored
   `prompts["query"]` via `model.encode(..., prompt_name="query")`.
3. Dense is applied only to the BM25+graph top-`dense_top_m` units (default 50) with a
   text-sha256 vector cache.

**Rejected.** CodeRankEmbed as Ferret default (remote code executed on every user machine;
no ONNX). SweRankEmbed (non-commercial license; cannot ship). Qwen3-Embedding-0.6B
(4× larger; torch required) — candidate for a later optional config. jina rerankers
(CC-BY-NC). fastembed (does not support these models out of the box; pins hub < 2.0) [R:stack].
Embedding *all* units of every snapshot for Ferret (CPU cost; B2/B3 do it only because
that is how those baselines are defined).

**Consequences.** Whether dense helps is decided on dev in S4-02 (and kept/dropped in S4-04); default
`dense_enabled` is set by that experiment and recorded in EXPERIMENTS.md.
