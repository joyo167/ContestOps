# Complaint routing evaluation

The [selection protocol](labeling.md#predeclared-comparison) preceded training. The [dataset card](dataset-card.md) defines the corpus. Validation chose mixed logistic regression before the [challenge](../../fixtures/routing-challenge.txt) was written or the test scores were calculated. The held-out partitions are now regression references.

## Comparison

All 90 test reports contribute a top-class prediction before service abstention. P, R and F1 are macro averages. Equal support makes weighted F1 equal to macro F1. Challenge F1 uses 30 scored cases. Training seconds include calibration, export and checks. Each size is the serialized model JSON in bytes, excluding shared code. RSS is the cumulative process peak in MiB at that step, so it includes earlier fits. Median and P95 measure warm single-report adapter computation in milliseconds, excluding file verification, API and queue time.

| Method | Val F1 | Accuracy | P | R | F1 | Challenge F1 | Train s | Median ms | P95 ms | Bytes | Peak MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| majority | 0.0476 | 0.1667 | 0.0278 | 0.1667 | 0.0476 | 0.0476 | 0.0000 | 0.0028 | 0.0041 | 131 | 121.06 |
| rules | 0.6273 | 0.5444 | 0.7379 | 0.5444 | 0.5598 | 0.2459 | 0.0000 | 0.0163 | 0.0234 | 128 | 121.2 |
| counts | 0.6684 | 0.7556 | 0.7678 | 0.7556 | 0.7530 | 0.6310 | 0.0274 | 0.0144 | 0.0195 | 138712 | 123.2 |
| tfidf_nb | 0.6393 | 0.7889 | 0.7900 | 0.7889 | 0.7840 | 0.5082 | 0.0317 | 0.0160 | 0.0247 | 71102 | 124.61 |
| handbook | 0.6394 | 0.7667 | 0.7681 | 0.7667 | 0.7649 | 0.5792 | 0.0556 | 0.0153 | 0.0199 | 74769 | 127.67 |
| svm | 0.6864 | 0.7667 | 0.7662 | 0.7667 | 0.7645 | 0.6647 | 0.0132 | 0.0149 | 0.0218 | 74540 | 128.09 |
| unigram | 0.6761 | 0.7444 | 0.7411 | 0.7444 | 0.7419 | 0.6995 | 0.0619 | 0.0183 | 0.0237 | 167465 | 128.27 |
| mixed | 0.7196 | 0.8111 | 0.8110 | 0.8111 | 0.8074 | 0.6125 | 0.4727 | 0.0961 | 0.1426 | 1507237 | 152.03 |
| compact | 0.7061 | 0.8000 | 0.8029 | 0.8000 | 0.8000 | 0.5822 | 0.3653 | 0.0878 | 0.1404 | 893930 | 152.78 |

Majority resolves ties alphabetically. Rules count matching words. Counts and tfidf_nb use multinomial Naive Bayes. Handbook uses the balanced logistic reference with word 1–2 grams and minimum frequency two. SVM is LinearSVC. Unigram uses logistic regression with C = 2, sublinear term frequency and minimum frequency one. Compact caps each branch at 5,000 terms and uses C = 2. The [selected configuration](model-card.md) outperformed both simpler baselines on validation. Unigram beat mixed on challenge. No reselection followed.

Across 1,000 whole-contest bootstrap draws, test macro F1 had a descriptive 95% interval of 0.7574–0.8614. Only three test contest families contribute. Related scenarios move together. This is weak uncertainty evidence.

## Per-topic errors

Rows are actual topics. The six count columns are predictions.

| Actual | Access | Execution | Other | Standings | Statement | Verdict | P | R | F1 | Abstain |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Access | 13 | 1 | 0 | 0 | 0 | 1 | 0.812 | 0.867 | 0.839 | 0.267 |
| Execution | 2 | 11 | 1 | 0 | 0 | 1 | 0.733 | 0.733 | 0.733 | 0.533 |
| Other | 1 | 2 | 9 | 0 | 3 | 0 | 0.818 | 0.600 | 0.692 | 0.533 |
| Standings | 0 | 0 | 0 | 15 | 0 | 0 | 0.938 | 1.000 | 0.968 | 0.600 |
| Statement | 0 | 0 | 1 | 0 | 13 | 1 | 0.765 | 0.867 | 0.812 | 0.400 |
| Verdict | 0 | 1 | 0 | 1 | 1 | 12 | 0.800 | 0.800 | 0.800 | 0.533 |

Each row contains 15 examples. Three Other reports were read as Statement. Two Execution reports were read as Access. In one high-impact miss, “job blocked provisioning isolated workspace” shared the language of denied access. It went to review. The model missed 11 of 54 reports with five or fewer tokens. Two of nine reports containing digits, question marks, exclamation marks, underscores or repeated plus signs were wrong. That small proxy combines technical punctuation and noise.

Rules missed “Must output be sorted?” while the model recognized Statement. Rules caught “WA appears based on previous reset rule” while the model chose Statement. Topic words such as reset and terms shared by judge and infrastructure can pull the score away from the requested remedy. Better independent reports about disputed outcomes and indirect language are needed.

## Operating point

Calibration uses training folds only. Validation thresholds use the remaining confidence gates from the [model card](model-card.md). Incorrect is the share of suggested routes that were wrong. All validation operating points had zero high-severity suggestion errors.

| Threshold | Suggestions | Coverage | Incorrect | Selective accuracy | Manual |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.4 | 71 | 78.889% | 16.901% | 83.099% | 21.111% |
| 0.45 | 71 | 78.889% | 16.901% | 83.099% | 21.111% |
| 0.5 | 70 | 77.778% | 15.714% | 84.286% | 22.222% |
| 0.55 | 67 | 74.444% | 13.433% | 86.567% | 25.556% |
| 0.6 | 58 | 64.444% | 13.793% | 86.207% | 35.556% |
| 0.65 | 54 | 60.000% | 11.111% | 88.889% | 40.000% |
| 0.7 | 49 | 54.444% | 10.204% | 89.796% | 45.556% |
| 0.75 | 45 | 50.000% | 4.444% | 95.556% | 50.000% |
| 0.8 | 40 | 44.444% | 5.000% | 95.000% | 55.556% |
| 0.85 | 32 | 35.556% | 0.000% | 100.000% | 64.444% |
| 0.9 | 25 | 27.778% | 0.000% | 100.000% | 72.222% |
| 0.95 | 18 | 20.000% | 0.000% | 100.000% | 80.000% |

The 0.75 cutoff gave the widest coverage satisfying the predeclared criteria. It left 45 of 90 validation reports for manual review. On test, 45 of 47 suggestions were correct, with 43 abstentions. A false accept report went to Standings at 0.81 and a withdrawal request to Access at 0.91. Ten-bin expected calibration error was 0.0704 on validation, 0.0669 on test and 0.1504 on challenge. Negative log losses were 0.7624, 0.5566 and 0.8710 respectively.

## Challenge

The mixed classifier was correct on 19 of 30. Ten of 11 suggestions were correct. Five high-impact misses were deferred. Four of five Standings cases were missed. The model read a repaired verdict with a still-incorrect team position as Verdict at 0.93. The word judge was an unreliable cue. All six unresolved probes went to manual review. These examples were separately authored by the same AI and do not establish human generalization.

Use the [operator guide](phase-5.md) to regenerate all configuration-specific matrices, class support, high-impact errors, explanations, log loss and operating points from the immutable local bundle. The generated comparison table, plots and error logs stay outside Git.
