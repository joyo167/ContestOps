# Model card for local complaint routing

The selected mixed logistic regression predicts the reported symptom. Its output may help a contest director triage synthetic reports. It cannot establish cause, determine urgency, issue decisions or modify standings. Keep direct inspection available.

## Training

The [pipeline](../../intelligence/training/fit.py) uses lowercase word unigrams and bigrams with minimum frequency one and character 3–5 grams with minimum frequency two, capped at 12,000 character terms. Sublinear term frequencies and smoothed inverse document frequencies receive L2 normalization per branch. The concatenated representation has 2,908 word and 6,206 character dimensions. Fit balanced logistic regression with C = 4, at most 1,000 iterations and seed 41. Words keep AC, WA, TLE, 10101, posedge and clk_net. Character features capture partial matches. Single-letter tokens are omitted by the word tokenizer. Case and punctuation can carry information that this representation loses.

Class order is Access, Execution, Other, Standings, Statement, Verdict. Compare [all nine configurations](routing-results.md). Only validation macro F1 determines selection. Fit one positive temperature per probabilistic configuration by minimum log loss on four whole-contest training folds. The selected temperature 0.5 reduced training out-of-fold log loss from 0.9712 to 0.7455. Calibration was estimated with few families. A high score can still be wrong.

The inference adapter computes sparse features and linear scores from JSON. Export checks the fitted pipeline's training predictions. The alternatives are the next two categories. Feature contributions multiply a feature by the difference between the top two class weights, before temperature scaling. They omit the intercept and negative contributions. They explain part of a score difference only. Top global weights are contrasts with the class average. Frequent terms include login, run, penalty and checker. The words “the” and “please” also distinguish some classes, evidence of writing-style shortcuts. Rule votes and SVC margins remain uncalibrated and always require manual routing.

## Operating policy

Use the [predeclared checks](labeling.md#predeclared-comparison) with threshold 0.75. Insufficient input includes fewer than two distinct non-common tokens or no recognized word contribution. Additional review triggers include explicit uncertainty, conflicting topic keywords, a small gap and low score. This heuristic can miss unfamiliar language and may defer clear reports. Every suggested route still requires human confirmation. Manual assignments and overrides stay in PostgreSQL and never feed training.

## Provenance and safety

The evaluation used training commit `f21e5e0`, dataset complaints-v1 and freeze `e4f3f42d1ae529e542c982eedeb2da507d49ecc83f59c5ef972eee4ebf146050`. Local bundle `473a7d50f6d98ed5cf985b68882c5730c00755a6a5b0856e4ec3c9f071b8859d` contains configuration, weights, split manifest, training timestamp, versions, evaluation metrics and operating points. Timestamps and timings change the digest on a new run. Dependencies were NumPy 2.6.0, pandas 3.1.2, SciPy 1.18.1, scikit-learn 1.10.0 and Matplotlib 3.11.2. The locked solver warns that C is deprecated. Revalidate equivalent regularization before upgrading.

The [runtime](../../intelligence/inference/routing.py) accepts only local content-addressed JSON selected by an operator. Verify checksum, format, selected entry and labels before reading. No pickle, Python object upload or external model download is used. Checksums detect accidental changes. A malicious local writer could replace both pointer and artifact, so protect the machine and registry. A missing or disabled model leads to manual review. Follow the [runbook](phase-5.md) for activation and rollback. External generalization, independent annotation and multilingual coverage remain unverified.
