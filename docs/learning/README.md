# Learning notes

Organize future notes by roadmap phase, then by topic. For example, a future note might live at `phase-01/scoring-ties.md`. Link to the relevant requirement, decision and engineering evidence. State what remains uncertain.

Prefer worked explanations without mandatory quizzes. For example, trace Ada's earlier failure through the [original and trial boards](../product/reference-scenario.md#hand-calculation), then explain why changing the first AC changes the penalty. Record questions and limits separately from the worked answer.

## Topic outline

| Section | What to capture |
| --- | --- |
| Fundamentals | Define the vocabulary, assumptions and invariants. |
| Internal working | Trace a small example through each step and explain state changes. |
| Motivation | Identify the contest problem that requires this concept. |
| Alternatives | Explain another viable solution. |
| Trade-offs | Compare correctness, complexity, cost and maintainability. |
| Scalability | Describe growth in time, memory, storage or coordination. |
| Failure scenarios | Show an edge case, its symptoms and a recovery strategy. |
| Practical implementation | Link reproducible examples, tests or measured observations when available. |
| Interview questions | Optionally include reasoning questions and a follow-up that changes an assumption. |
| Understanding verification | Record the exercise, external teaching feedback, gaps and next review. |

Keep all examples synthetic and omit personal information. Writing a note, merging code or passing tests does not establish understanding. The [progress tracker](../engineering/progress.md) records external teaching coverage separately from verification. Coverage does not establish independent mastery. Leave mastery unverified unless independently demonstrated and confirmed.
