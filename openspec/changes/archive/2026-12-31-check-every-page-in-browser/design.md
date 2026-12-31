## Context

`e2e/fixtures.ts` has the automatic fixture `policyViolations`: it collects console errors with the text "Content Security Policy", and `take()` lets a test expect one. Everything needed for more kinds of failure is there.

Measured on 2026-12-31 with a temporary test on seeded data (13 views, 1280 and 375 px, light and dark; about 16 seconds per combination): no uncaught error, no 5xx answer, no sideways scrolling, one `h1` everywhere. axe reported four kinds of finding, all "serious":

| ID | Where | Finding |
|---|---|---|
| A11Y-1 | dashboard | The chart is `aria-hidden`, but Recharts makes its drawing focusable. |
| A11Y-2 | account, dark | White on the light red of dangerous buttons: 2.88 instead of 4.5. |
| A11Y-3 | dashboard, light | Gray topic on a gray chip: 4.34 instead of 4.5. |
| A11Y-4 | account, dark | A link inside a sentence differs only by color: 2.47 instead of 3. |

## Goals / Non-Goals

**Goals:** a mistake that any page shows by itself is found without anybody writing a test for it.

**Non-Goals:** a full accessibility audit (axe finds only part of the problems; keyboard paths and screen readers stay in `ideas.md` §18); closed menus and dialogs; comparing pictures; other browsers; difficult data (`seed-hard-cases`).

## Decisions

**D1. One fixture for all kinds.** `policyViolations` becomes `pageProblems` with the same `seen` and `take()`. It listens on the browser context, so a second tab counts too:

- `weberror`: any uncaught error;
- `console` of type `error`, without "Failed to load resource" (the same failure is reported below, with its address);
- `response` with a status of 400 or more, except 401: every signed-out page asks who is signed in and gets 401, and logging out while requests run gives more of them;
- `requestfailed` for the app's own origin, except `net::ERR_ABORTED`: leaving a page cancels requests.

The test of a missing recommendation takes its 404. *Alternative:* a second fixture beside the first: two mechanisms for expecting a problem.

**D2. The wording canary stays**, and gets a neighbor: a page that throws on purpose must be recorded. Otherwise a mistake in the fixture would silence everything.

**D3. One test per page, all four combinations inside it.** The page is opened once, then resized and recolored (`emulateMedia`). That names the broken page in the report and keeps the requests of the shared seeded user far below the limit of 300 per minute; opening each combination anew came close to it.

**D4. The list of pages is checked against the router.** The specs cannot import the app's routes (another TypeScript project, `@/` paths), so the list lives in `e2e/pages.ts`, and a Vitest test compares it with the paths in the text of `routes.tsx`. A new page without a check fails there.

**D5. `axe-core` directly, run with `page.evaluate`.** Tried: the page's policy does not block it. `@axe-core/playwright` would add a second package for the same call. Its default rules, no exceptions list: today nothing needs one.

**D6. Fixes at the cause.** A11Y-1: `accessibilityLayer={false}` on the chart; the list below it is its accessible form already. A11Y-2: a color `--destructive-foreground` for text on the red (white in light, near black in dark), because the same light red is needed as text color elsewhere. A11Y-3: the chip uses `text-secondary-foreground`. A11Y-4: the link inside the sentence is always underlined. `SavedPage` and `SearchPage` use the same classes, but for links that stand alone, as on the cards of the dashboard, which axe accepts.

## Risks / Trade-offs

- [A later axe version brings new rules and fails a dependency update] → The version is locked; an update is deliberate, and a new finding is usually right.
- [Problems after a test's last step are missed] → Accepted earlier (E2E-3).
- [A harmless console message of a library fails tests] → None exists today. `take()` covers a single test; anything wider needs a reason in the fixture.
