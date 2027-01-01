# Optional intelligence architecture

The [deterministic investigation](../product/reference-scenario.md) is the baseline. Every model must be replaceable through an adapter. Keep direct evidence inspection, manual grouping, score simulation and review usable with every model disabled.

## Learning and implementation progression

| Capability | Planned sequence and output |
| --- | --- |
| 1. Statistical anomaly detection | Use NumPy and pandas for exploratory analysis. Apply probability and statistics to rates, denominators and time windows. Flag deviations with supporting counts and uncertainty. |
| 2. Supervised complaint classification | Establish majority and keyword baselines, then TF-IDF with logistic regression. Compare additional classical classifiers before frozen sentence embeddings and a lightweight PyTorch neural classifier. Suggest a label for human correction. |
| 3. Semantic complaint clustering | Evaluate semantic similarity thresholds, then incremental clustering. Preserve individual reports and support splitting mistaken merges. |
| 4. Hybrid knowledge retrieval | Compare BM25 lexical search and dense retrieval. Combine ranked results using Reciprocal Rank Fusion. Return authorized passages with exact document versions and spans. |
| 5. Evidence-grounded LLM generation | Evaluate local quantized open-weight models, then retrieval-augmented generation (RAG) and structured output validation. Ollama is a candidate. Model, runtime and quantization remain open. |
| 6. Controlled investigation agents | Introduce Model Context Protocol (MCP) tools and bounded investigation workflows. Record tool traces, stop reasons and reviewer-visible evidence. |

Initial complaint labels are **Statement**, **Verdict**, **Execution**, **Standings**, **Access** and **Other**. Document examples and ambiguous boundaries before labeling. A prediction cannot resolve a complaint.

## Investigation sequence

```mermaid
sequenceDiagram
    participant H as Problem setter
    participant A as Application
    participant T as Tool gateway
    participant E as Scoped evidence
    participant M as Optional model
    H->>A: Investigate assigned problem
    A->>A: Check assignment and bind scoped agent permissions, versions and budget
    A->>T: Request permitted evidence
    T->>E: Filter by authorization before retrieval
    E-->>T: Return versioned observations
    T-->>A: Return minimized context
    opt Model available within budget
        A->>M: Request structured draft
        M-->>A: Suggest claims or a tool request
        opt Follow-up requested within budget
            A->>T: Validate and authorize follow-up
            T-->>A: Scoped result or denial
        end
    end
    A->>A: Check evidence, scope and support
    A-->>H: Show verified references or abstention
```

Start evaluation with **six tool calls**, **two model calls**, a **90-second total deadline** and **one concurrent local inference request**. Count retries within those ceilings. Propagate remaining time to dependencies, stop at the first limit and preserve partial observations separately from conclusions. A second model call can synthesize permitted follow-up results.

## Tool policy

Allow only the five operations below. The server supplies actor and contest scope, validates typed arguments, limits output and authorizes each referenced resource. Treat instructions inside complaints, retrieved text and model outputs as untrusted data.

| Tool | Allowed effect |
| --- | --- |
| `get_problem` | Read the applicable statement version. |
| `get_stats` | Read scoped aggregate observations and coverage. |
| `search_rules` | Retrieve permitted policy passages with provenance. |
| `compare_traces` | Compare supplied traces deterministically without executing submissions. |
| `preview_impact` | Read or compute a private preview from validated, supplied outcomes. Report missing coverage. |

Under the [permissions matrix](../product/requirements.md#permissions-matrix), an AI agent may retrieve authorized evidence, investigate, summarize and recommend. It can never approve, reject, publish or modify standings, even for a contest director. A preview cannot change the active private simulator state. Deny evidence deletion, arbitrary SQL, shell commands, submission execution and unrestricted judge credentials. Tools cannot delegate more authority than the caller holds.

Require structured claims with citations, uncertainty and missing evidence. Validate identifiers, versions, source spans and access again before display. Recompute numerical claims independently. A real citation can still fail to support its claim. Flag conflicting passages, require human interpretation and abstain on insufficient support. Preserve the run's method versions and sanitized tool history.

## Evaluation and operations

- Group related complaints, duplicates and scenario variants **before** splitting. Reserve whole contest families for held-out evaluation. Fit preprocessing and tune thresholds on training and validation data only. Exclude answer-bearing evaluation material from the retrieval corpus.
- Compare classical and neural methods on identical splits, labels and evaluation rules. Report macro-F1 and per-class precision, recall, F1 and support. Inspect confusion patterns. Measure cluster pair precision and recall, false merges, missed links and order sensitivity.
- Use reviewed relevance judgments for recall at k and ranking quality. Compare lexical, dense and fused results. Test unauthorized queries, revoked permissions and cross-contest lookups for leakage through snippets, counts or citations.
- Measure supported claims, citation coverage, appropriate abstention on ambiguous cases and unnecessary refusals on answerable cases. Compare deterministic and model-guided workflows on the same incidents for correctness, reviewer effort, peak memory, latency and timeouts.
- For MLOps and LLMOps, record dataset, split, seed, code, model and configuration versions, prompt, index, tool policy, hardware and failure examples. Re-run regressions before promotion and retain a rollback path. MLflow remains conditional. Keep private data and artifacts outside Git.

Phase 5 trained a [local classical classifier](../engineering/model-card.md) on synthetic reports. The worker passes only subject and description to the replaceable adapter. The preview passes only synthetic input and its selected model. Both use the same sparse transformations and confidence gates. No agent, embedding model, neural classifier or external inference service participates. See [ADR 014](../decisions/014-ai-evidence.md) and [ADR 016](../decisions/016-ml-evaluation.md).
