# Console design and client architecture

The [React entry point](../../apps/web/src/main.tsx) owns the responsive sidebar, contest selector, theme preference and frozen observation dialog. The local workspace has no signed-in user. A fixed observation time in UTC identifies the last source capture. The stale indicator concerns the connection to the local API.

| URL within /{contest} | Investigation task |
| --- | --- |
| /overview | Read activity by interval, verdict mix, per-problem outcomes and open cases. Expand elapsed minutes for a table. |
| /incidents | Search descriptions and filter by problem, severity or status. |
| /incidents/inc-001 | Inspect linked reports, the rule, first mismatch, matched windows, original revisions, proposed outcomes and saved impact. |
| /complaints | Read and filter the manually linked reports and follow a case link. |
| /standings | Select a board and problem, expand a player and inspect the first accepted submission and charged IDs. |
| /simulator | Choose an incident and proposal. Run a private calculation or inspect its blocker. |

Use regional for the larger demonstration and synthetic-1 for Logic Sprint. [Typed requests](../../apps/web/src/client.ts) use openapi-fetch with a generated schema. Regenerate it with `make contracts` after changing FastAPI. TanStack Query caches keyed requests, including contest and snapshot for evidence. The active aggregate query polls at three-second intervals, deduplicates pending reads and pauses interval refresh when hidden. Failures preserve the last successful aggregate and expose retry. A changed snapshot remounts the work area. React Router holds navigation, filters and pagination. The client formats results supplied by Python.

[Tokens](../../apps/web/src/style.css) use the original cream and graphite palette, a slightly lighter dark border, 8 px spacing units, variable Inter and IBM Plex Mono served locally under OFL licenses. Red marks discrepancies, urgent values and focus. Text also identifies severity, hypothetical results and gaps. The original open-ring mark and small dot grid distinguish the console. System is the initial theme. Explicit preferences persist locally. Reduced motion removes transitions.

The [timing diagram](../../apps/web/src/trace.tsx) derives step paths from binary samples. Hover, focus or select a clock to update the readout. The mismatch retains its highlighted column. A table provides all values without interpreting the graphics. The responsive layout moves the rule beside or immediately below the waveform, keeps wide tables scrollable and pins the participant column on standings.

Local Chrome review covered both themes at 390 × 844, 768 × 1024, 1280 × 800, 1440 × 900 and 1920 × 1080. The second pass tightened laptop standings columns, moved mobile statement context and checked menu, dialog and keyboard focus. Captures under ignored `artifacts/` stay local.

## Phase 2 follow-up audit

The locked [Playwright projects](../../apps/web/playwright.config.ts) run with one worker. Each engine passed nine application journeys, a keyboard inspection test and twelve [axe checks](../../apps/web/tests/accessibility.spec.ts) on all six screens in light and dark mode. The local runs used Chromium 161.0.8219.4, Firefox 162.0.1 and Playwright WebKit 27.2. They do not establish actual Safari behavior.

The initial scan identified a snapshot label mismatch, nested interaction in the timing SVG and an undersized link. The corrected button exposes the visible observation, the SVG is a named group with individually focusable clocks, and links and summaries have larger hit areas. Form boundaries and selected themes use stronger contrast. WebKit required explicit focus restoration on dialog close. Scrollable tables expose named focusable regions. Regressions cover keyboard and pointer input, dialog and mobile menu return focus, reduced motion, location history, recovery, stale evidence and late simulation responses.

The final local run reported zero automated violations across 36 scans using the WCAG 2.0, 2.1 and 2.2 A and AA rule tags available in axe. All six screens fit 320 and 640 CSS pixels without page-wide overflow in the tested states. Tables scroll inside their own regions. A separate Chromium tab-zoom check verified 200% at a 1,280-pixel starting width on all six views. Representative images are local under `artifacts/review/`.

Automated checks cannot certify WCAG conformance. Review axe's incomplete contrast and semantics findings, the spoken waveform and table sequence with assistive technology, high-contrast modes, real touch ergonomics, browser zoom outside Chromium and actual Safari with VoiceOver. Continue manual checks in error and loading states.
