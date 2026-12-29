# System context

The first evidence source is synthetic. Future RTL Judge observations require a separately authorized, controlled read-only adapter. Official submissions, execution, re-execution and publication remain with the judge.

```mermaid
flowchart LR
    Source["Synthetic contest"] -->|Attempts and trials| Ops["ContestOps"]
    Judge["RTL Judge"] -->|Read-only observations| Ops
    Reporter["Participant"] -->|Private complaint| Ops
    Ops -->|Own receipt and approved public information| Reporter
    Ops -->|Sanitized synthetic demo| Visitor["Public visitor"]
    Rules["Approved rule versions"] --> Ops
    Setter["Problem setter"] -->|Assigned problem proposal| Ops
    Ops -->|Assigned evidence| Setter
    Ops -->|Scoped evidence and history| Reviewer["Reviewer"]
    Ops -->|Eligible private simulation| Director["Contest director"]
    Director -->|Approve or reject with rationale| Ops
    Ops -->|Authorized evidence| Agent["AI agent"]
    Agent -->|Draft findings| Ops
    Ops -->|Health and lag| Operator["Operator"]
```

## Authority and trust

| Boundary | Permitted exchange | Required protection |
| --- | --- | --- |
| Judge to adapter | Allowed identifiers, timestamps, verdicts and revisions | Validate source, scope and ordering. Keep credentials inside the adapter. Never run participant code in backend or AI workers. |
| Participant to application | Private complaint, own receipt and approved public information | Validate receipt ownership. Treat text as untrusted and minimize personal data. |
| Public demonstration | Sanitized synthetic examples only | Isolate the demonstration from contest records and private endpoints. |
| Rules to investigation | Authorized statement and policy versions | Pin effective versions and surface ambiguity or conflict. Recheck permissions when displaying citations. |
| Investigation | Assigned setters inspect scoped evidence and propose corrections. Reviewers read authorized evidence and history. | Neither role grants approval or rejection. |
| AI agent | Retrieve authorized evidence, investigate, summarize and recommend | Enforce the tool allowlist. Never decide, publish or modify standings. |
| Contest director to simulator | Approve or reject an eligible private version with a rationale | Enforce the [permissions matrix](../product/requirements.md#permissions-matrix) at commit. A decision has no official effect. |
| Platform to operator | Redacted health, lag and failure signals | Operational access alone grants no participant data or approval rights. |

A real adapter needs independent reconciliation of source and deployed behavior, stable identifiers, read permissions, clock semantics, rate limits and replay guarantees. Preserve synthetic provenance through storage, retrieval and evaluation. Keep private exports outside Git. See [requirements](../product/requirements.md).
