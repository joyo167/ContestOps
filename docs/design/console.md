# Console design and client architecture

The [React entry point](../../apps/web/src/main.tsx) owns the responsive sidebar, contest selector, theme preference and frozen observation dialog. The public synthetic workspace has no signed-in user. A fixed observation time in UTC identifies the last source capture. The stale indicator concerns the connection to the local API.

| URL within /{contest} | Investigation task |
| --- | --- |
| /overview | Read activity by interval, verdict mix, per-problem outcomes and open cases. Expand elapsed minutes for a table. |
| /incidents | Search descriptions and filter by problem, severity or status. |
| /incidents/inc-001 | Inspect linked reports, the rule, first mismatch, matched windows, original revisions, proposed outcomes and saved impact. |
| /complaints | Read and filter the manually linked reports and follow a case link. |
| /standings | Select a board and problem, expand a player and inspect the first accepted submission and charged IDs. |
| /simulator | Choose a predefined proposal or construct and compare private custom scenarios. |

Use regional for the larger demonstration and synthetic-1 for Logic Sprint. [Typed requests](../../apps/web/src/client.ts) use openapi-fetch with a generated schema. Regenerate it with `make contracts` after changing FastAPI. TanStack Query caches keyed requests, including contest and snapshot for evidence. The active aggregate query polls at three-second intervals, deduplicates pending reads and pauses interval refresh when hidden. Failures preserve the last successful aggregate and expose retry. A changed snapshot remounts the work area. React Router holds navigation, filters and pagination. The client formats results supplied by Python.

[Tokens](../../apps/web/src/style.css) use the original cream and graphite palette, a slightly lighter dark border, 8 px spacing units, variable Inter and IBM Plex Mono served locally under OFL licenses. Red marks discrepancies, urgent values and focus. Text also identifies severity, hypothetical results and gaps. The original open-ring mark and small dot grid distinguish the console. System is the initial theme. Explicit preferences persist locally. Reduced motion removes transitions.

The [timing diagram](../../apps/web/src/trace.tsx) derives step paths from binary samples. Hover, focus or select a clock to update the readout. The mismatch retains its highlighted column. A table provides all values without interpreting the graphics. The responsive layout moves the rule beside or immediately below the waveform, keeps wide tables scrollable and pins the participant column on standings.

Local Chrome review covered both themes at 390 × 844, 768 × 1024, 1280 × 800, 1440 × 900 and 1920 × 1080. The second pass tightened laptop standings columns, moved mobile statement context and checked menu, dialog and keyboard focus. Captures under ignored `artifacts/` stay local.

## Custom scenarios

Choose **Custom Scenario** in the simulator. The contest selector keeps this mode active. Select a problem with an investigation, then its incident. Missing trace evidence and ambiguous statements remain blocked. Inspect the frozen ID and epoch before changing verdicts. The [editor](../../apps/web/src/scenario.tsx) counts edits and unchanged attempts over the entire affected set. Search and original-verdict filters narrow the view. Select all applies to every matching page. Changing a filter clears selection and retains edits. Restore returns one row to its observed verdict. Clear edits retains the filters. Reset to baseline also clears filters, selection, name and comparison source.

**Save scenario** keeps a named set of inputs in session storage for the current tab, contest, snapshot, investigation and problem. To compare A with B, load B and select A under **Compare with**. Choose Original to compare either one with the baseline. Delete removes the loaded name from the tab. Reset leaves named inputs available. These inputs are private synthetic hypotheses with no audit or decision status.

**Run simulation** locks the editor during the request. Failures retain edits. A change to the input set or reference hides obsolete results. A successful calculation focuses the [impact comparison](../../apps/web/src/impact.tsx), reports server computation time for custom runs and indicates identical repeats. Predefined trials show round-trip time and verify the immutable saved projection on replay. The server supplies all scoring, rank, movement and top-100 membership data. Filters and paging preserve global ranks. Rank motion uses stable identities within the visible page and respects reduced motion.

## Phase 2 follow-up audit

The locked [Playwright projects](../../apps/web/playwright.config.ts) run with one worker. Each engine passed nine application journeys, a keyboard inspection test and twelve [axe checks](../../apps/web/tests/accessibility.spec.ts) on all six screens in light and dark mode. The local runs used Chromium 161.0.8219.4, Firefox 162.0.1 and Playwright WebKit 27.2. They do not establish actual Safari behavior.

The initial scan identified a snapshot label mismatch, nested interaction in the timing SVG and an undersized link. The corrected button exposes the visible observation, the SVG is a named group with individually focusable clocks, and links and summaries have larger hit areas. Form boundaries and selected themes use stronger contrast. WebKit required explicit focus restoration on dialog close. Scrollable tables expose named focusable regions. Regressions cover keyboard and pointer input, dialog and mobile menu return focus, reduced motion, location history, recovery, stale evidence and late simulation responses.

The final local run reported zero automated violations across 36 scans using the WCAG 2.0, 2.1 and 2.2 A and AA rule tags available in axe. All six screens fit 320 and 640 CSS pixels without page-wide overflow in the tested states. Tables scroll inside their own regions. A separate Chromium tab-zoom check verified 200% at a 1,280-pixel starting width on all six views. Representative images are local under `artifacts/review/`.

Automated checks cannot certify WCAG conformance. Review axe's incomplete contrast and semantics findings, the spoken waveform and table sequence with assistive technology, high-contrast modes, real touch ergonomics, browser zoom outside Chromium and actual Safari with VoiceOver. Continue manual checks in error and loading states.

The custom workspace pass added five journeys per engine. The expanded suite passed 27 cases in each engine, including 42 axe scans in total with no reported violations under the same tags. Local Chromium captures before and after the s4 edit calculation cover both themes at 1440 × 960, 1280 × 800 and 390 × 844 under ignored `artifacts/scenarios/`. At phone width, the ID, problem, time and edited indicator share the participant cell to keep verdict controls in view. The wider impact table scrolls inside a focusable region.

## Live Monitor

The [private monitor](../../apps/web/src/monitor.tsx) shares the operational account, contest selector, theme, typography and responsive navigation. Open /operations with view=monitor or view=replay for the clock, view=analysis for the table, view=alerts for evidence and view=health for director-only System Health.

The top strip shows the shared virtual clock, speed, delivery count and freshness. Aggregate values refer to the selected problem and intersecting two-minute windows. The latest judge and queue medians use the most recent nonempty settled sample. Hover or focus the plot for exact readings. Enter opens the source table. The metric selector switches between observed WA and its rolling reference, submission volume, report volume, judge service and queue time. Mixture counts and a numeric table supplement the charts. Heatmap hatching means missing comparison data. A plus marks a 25-point increase, even if the detector's minimum samples are unavailable.

The signal rail spans the selected contest. Timeline buttons show the publication time, revision and state. A selection pins the displayed evidence while playback advances. Historical views hide current disposition and controls. For grouped signals, select a contributor to inspect its state and observations independently of the group summary. Transition rows separate recovery, renewed activity or withdrawal from trigger evidence. Each window has a named Events button for its source deliveries. Trigger comparisons use the saved historical sample. The current monitor chart continues to follow the replay clock. A dashed rolling reference may differ from the frozen confirmation baseline. Controls use the existing private command channel. See the [contract](../architecture/monitor.md#postgresql-and-api) and [browser checks](../../apps/web/tests/monitor.spec.ts).

## Complaint Intelligence

The director's Complaint Center includes the [routing workspace](../../apps/web/src/routing.tsx), an isolated prediction form, offline metrics and the previous participant update workflow. The inbox shows the last twelve active UTC hour buckets, all-hour table, category and problem tables, six results per page and a detail pane. Reviewed categories take precedence over eligible suggestions in counts. Deferrals remain unassigned. Low or ambiguous counts include scored estimates requiring review. The backlog and failures reflect the latest processing job or an unavailable model. The correction count counts explicit correction actions.

Selecting a report shows subject, body, problem, any submitted reference, alternatives, score type, supporting terms and the full timeline. Mobile selection brings the detail pane into focus. New predictions preserve the existing human route. The model cannot create an incident link. The director uses the ordinary version-checked link command.

The isolated form clears results on edit and compares two backend responses for the same text. Evaluation tables distinguish validation, test and challenge data. Manual fallback is visible when inference is unavailable. See [browser checks](../../apps/web/tests/routing.spec.ts) and the [guide](../engineering/phase-5.md).
