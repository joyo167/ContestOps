# Future read-only export requirements

No live path is enabled. This specification records prerequisites from the [source comparison](compatibility.md). The offline fixture is a proposed projection and cannot demonstrate that RTL Judge can supply these guarantees.

1. Obtain explicit authorization and a minimized synthetic or pseudonymous contest-wide export. Exclude code, output, names, avatars, tokens and unrelated contests. Bind the projection version, source instance and stable contest scope.
2. Supply the complete participant registry, contest problem IDs, clock bounds, timezone convention, source precision and applicable scoring policy. State which computation is authoritative when the worker and standings handler disagree.
3. Freeze all pages at the same epoch. Supply a replayable boundary, source observation time, totals and integrity checks so truncation and cross-epoch pagination are detectable. Include unsolved pairs and participants outside the top 100.
4. Provide immutable submission IDs, submission instants, monotone per-attempt revision order, unique source event IDs and full judgment history. Retries must preserve event identity. Attempt counts and mutable final verdicts alone cannot recover history.
5. Resolve pending, CE, RE and TLE semantics, same-time evidence selection, ranking tie order and the top-100 cutoff with the contest authority. Any incompatible policy needs explicit versioning and review.
6. Supply separate versioned statement and trace provenance and trusted candidate outcomes for any hypothetical correction. ContestOps must reject missing evidence and conflicting revisions. It cannot execute submissions or write back to the judge.

Before enabling ingestion, reconcile synthetic exports against the deployed read path, verify access boundaries and prove retry, omission and late-revision behavior. No operational compatibility is claimed.
