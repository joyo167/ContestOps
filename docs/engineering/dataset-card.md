# Dataset card for complaints-v1

Local synthetic English reports for topic routing. The [labeling policy](labeling.md) was committed before fitting. A single AI author wrote the [scenario source](../../intelligence/training/scenarios.txt) and provisional labels. Each source line groups five separately phrased reports about one situation. The [materializer](../../intelligence/training/corpus.py) adds deterministic IDs, family assignments, time in seconds, language, status, version and a coarse severity proxy. No personal data, independent human adjudication or production sampling was used.

## Composition

| Split | Contest families | Scenario families | Per topic | Reports |
| --- | ---: | ---: | ---: | ---: |
| Training | 14 | 84 | 70 | 420 |
| Validation | 3 | 18 | 15 | 90 |
| Test | 3 | 18 | 15 | 90 |

Each of six topics has 20 scenarios and 100 reports. Class size ratio is 1.0. High severity flags selected blocking and outage phrases, low defaults to informational topics without those phrases, medium covers the rest. This produced 21 high, 381 medium and 198 low labels. Severity is a weak evaluation proxy. It is excluded from the classifier and has no operational authority.

Each artificial contest bundles one distinct situation per topic. Source position defines a contest independently of text. Seed 41 fixes the joint family shuffle. Scenario identifiers are scoped by topic. All five paraphrases remain together. The materialized row digest is `29db5dd5475b57a03d46a48d0cc85a6bebe009360c71d5ddc4822f7a156a66eb`. Preserve the source ordering, manifest and partition hashes for the next approved comparison.

| Topic | Unique terms | Frequent bigrams |
| --- | ---: | --- |
| Access | 272 | sign in, my account |
| Execution | 320 | build failed, timed out |
| Other | 280 | can we, how to |
| Standings | 300 | missing from, ac missing |
| Statement | 356 | in the, do we |
| Verdict | 353 | wrong answer, my output |

Reports span 8 to 76 characters with median 35. There are 3,387 tokens and 1,285 distinct terms, a type-token ratio of 0.379. Statement and Verdict share 100 terms. The short style, uneven technical vocabulary and repeated question syntax can make author habits predictive. Balanced class frequencies do not reflect a working contest.

## Validation and restrictions

The schema audit found zero missing values, normalized exact duplicates or character-trigram Dice similarities of at least 0.78. It rejects group leakage, cross-split near matches, invalid class membership and unexpected counts. Lexical checks can miss semantic overlap. Contest families are constructed groupings and share a writer. A family split cannot establish independence of human language.

Use only raw_redacted_text for training. Row order, scenario names, time, split, annotation metadata and IDs can leak labels. Keep them out of the pipeline. `make ml-eda` produces class and split tables, token and character distributions, vocabulary, overlapping terms and PNG charts under ignored `artifacts/routing`. This descriptive analysis was run after freezing. The challenge fixture contains 30 new indirect reports and six deliberately uncertain cases marked with a question mark. It was written separately after selection by the same AI author. The six uncertainty probes have no forced target and stay out of scored metrics. Follow the [human review workflow](labeling.md#review-workflow) before any broader use.
