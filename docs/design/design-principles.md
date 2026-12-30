# Design principles

**Proposed direction for future product surfaces.** See the [Phase 2 console](console.md) for the implemented subset.

## Visual identity

Pair the industrial minimalism associated with Nothing with the warmth of an editorial case file. Develop original typography, icons, patterns and layouts. The reference guides restraint and precision. Do not reuse proprietary assets, marks or logos.

An organizer should be able to identify the affected contest, the time of the last reliable observation and the next decision at a glance. Give the case narrative and its evidence more space than decorative elements.

- **Surfaces and color** — Use creamy, soothing backgrounds with dark ink in light mode and warm charcoal with pale text in dark mode. Follow the system theme by default and offer explicit light and dark overrides. Reserve red for urgent conditions or consequential actions, paired with text or an icon.
- **Typography and layout** — Establish a strong editorial hierarchy. Align timestamps and tabular numerals across rows, give long problem names room and keep prose readable. Use generous spacing between groups and tighter spacing within a related sequence.
- **Detail and motion** — Use subtle dot-matrix details for a recognizable identity away from dense data. Use brief, smooth transitions to preserve context when opening evidence or updating a timeline. Respect reduced motion and keep live updates from moving keyboard focus.
- **Data visualization** — Label units, sample sizes, time zones, denominators and missing intervals. Keep scales comparable. Distinguish observed values, estimates and simulations with labels and line styles. Provide a table or text equivalent and a path from an aggregate to the underlying observations.
- **Accessibility and responsive behavior** — Check contrast in every theme, visible focus, keyboard order, zoom and non-color cues. On narrow screens, prioritize scope, freshness and action status. Stack evidence and review details in reading order. Preserve context when scrolling wide tables.

## First end-to-end interface

**Incident Detail**, within Incident Center, is the first planned interface. Start with incident status, problem version and freshness. Align the two [Problem C traces](../product/reference-scenario.md) at clock five, show the supporting rule alongside the discrepancy, then expose affected attempts and both boards. Distinguish observed, hypothetical and unavailable values in text. Explain any blocked decision in place. Follow the [permissions matrix](../product/requirements.md#permissions-matrix). Show assigned setters a proposal action and reviewers a read-only history. Only contest directors see approval and rejection controls, with the private scope and rationale visible.

## Preliminary design tokens

| Role | Cream light | Warm charcoal dark |
| --- | --- | --- |
| Background | `#F5F3EE` | `#101110` |
| Surface | `#FCFBF8` | `#191A19` |
| Primary text | `#181818` | `#F2F1EC` |
| Secondary text | `#62625F` | `#A5A6A2` |
| Border | `#DEDDD7` | `#30312F` |
| Accent | `#C92B25` | `#FF625A` |

Contrast compliance is untested. Measure actual text, icons, focus indicators and control states against adjacent surfaces in both themes. Avoid relying on a faint border alone to identify a control.

Compare a system sans-serif with candidates such as Inter and IBM Plex Sans for editorial headings and body text. Evaluate a monospaced face such as IBM Plex Mono for trace bits. Check tabular figures, distinguishable 0/O and 1/l, dense table scanning, wrapping and zoom. Reserve original dot-matrix lettering for short nonessential labels. Evaluate readability with reduced motion and system theme changes before finalizing type or color.

## Proposed application sections

| Surface | Primary question and design intent |
| --- | --- |
| Overview | What needs attention now? Lead with unresolved cases and coverage gaps. |
| Live Monitor | When did the pattern change? Align a verdict timeline with filterable event rows. |
| Incident Center | What happened? Present chronology, ownership, affected scope and versioned evidence together. |
| Complaint Center | Which reports may be related? Preserve original wording and allow staff to correct groupings. |
| AI Investigator | Which claims can I verify? Pair draft claims with citations, uncertainties and an inference-unavailable state. |
| Knowledge Base | Which policy applies? Show source, effective version and relevant passage. |
| Rejudge Simulator | What might change? Compare hypothetical and observed results with persistent simulation labels. |
| Review Center | What changed since the proposal? Show evidence, eligibility and decision history. Require a director’s rationale before either decision. |
| Model Analytics | Where does a model fail? Compare versions, evaluation cohorts, baselines and error examples. |
| System Health | Can I trust the current view? Separate judge freshness, worker delay and inference availability. |
| Audit Logs | Who decided what and when? Provide a filterable history linked to the reviewed versions. |
| Settings | What does this change affect? Group contest scope, preferences and permitted integrations by responsibility. |

## Review criteria

Reject generic AI dashboard grids and meaningless metrics. Avoid excessive gradients, purple AI styling, glass effects, nested cards, repeated borders, rounded containers, decorative clutter and unnecessary animation. Use a separator or enclosure only where it clarifies a relationship.

Review future designs with realistic synthetic cases, including a quiet contest, delayed ingestion, conflicting reports, a revised verdict and disabled inference. Check that an organizer can still locate the source and understand which actions require contest director authority.
