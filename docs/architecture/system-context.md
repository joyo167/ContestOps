# System context

The first evidence source is synthetic. Future RTL Judge observations require a separately authorized, controlled read-only adapter. Official submissions, execution, re-execution and publication remain with the judge.

```mermaid
flowchart LR
    Source["Synthetic contest"] -->|Attempts and trials| Ops["ContestOps"]
    Judge["RTL Judge"] -->|Read-only observations| Ops
    Reporter["Participant or support staff"] -->|Complaint| Ops
    Rules["Approved rule versions"] --> Ops
    Ops -->|Evidence and private simulation| Reviewer["Authorized organizer"]
    Reviewer -->|Private decision| Ops
    Ops -->|Health and lag| Operator["Operator"]
```

## Authority and trust

| Boundary | Permitted exchange | Required protection |
| --- | --- | --- |
| Judge to adapter | Allowed identifiers, timestamps, verdicts and revisions | Validate source, scope and ordering. Keep credentials inside the adapter. Never run participant code in backend or AI workers. |
| Reporter to application | A complaint and references in an allowed contest | Treat text as untrusted. Separate reports from findings and minimize personal data. |
| Rules to investigation | Authorized statement and policy versions | Pin effective versions and surface ambiguity or conflict. Recheck permissions when displaying citations. |
| Organizer to simulator | Proposed outcomes, rationale and a private decision | Verify role and resource access. A decision has no official effect. |
| Platform to operator | Redacted health, lag and failure signals | Operational access alone grants no participant data or approval rights. |

A real adapter needs independent reconciliation of source and deployed behavior, stable identifiers, read permissions, clock semantics, rate limits and replay guarantees. Preserve synthetic provenance through storage, retrieval and evaluation. Keep private exports outside Git. See [requirements](../product/requirements.md).
