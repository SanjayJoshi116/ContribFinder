## Why

The browser tests fail only on a violation of the Content Security Policy. An uncaught JavaScript error or a server error in the background goes unnoticed while the text a test looks for appears. No browser test opens `/privacy` or `/sample`, and none uses a phone-sized window or the dark colors. A one-off look at every page on 2026-12-31 found no page error and no sideways scrolling, but four accessibility mistakes (`Bug_Backlog.md` A11Y-1 to A11Y-4). The interface revamp (`ideas.md` §18) will touch every page and needs this safety net first.

## What Changes

- Every browser test fails on an uncaught error, an error in the console, an unexpected error answer or a failed file, with a way to expect one on purpose.
- One test per page opens it wide and phone-sized, light and dark, and checks the same things: no sideways scrolling, exactly one main heading, no finding of the automatic accessibility check (axe).
- The four mistakes are fixed: the language chart takes the keyboard focus although it is hidden from screen readers; three contrasts are too low.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `web-client`: what makes a browser test fail; checks for every page; accessibility of the pages.

## Impact

- Frontend: `e2e/fixtures.ts`, `e2e/policy.spec.ts`, `e2e/dashboard.spec.ts`, a new `e2e/pages.spec.ts`; `LanguageChart.tsx`, `ui/button.tsx`, `index.css`, `RepositoryList.tsx`, `DataSection.tsx`.
- New development dependency `axe-core` (not shipped to users).
- CI: about 20 seconds more in the browser test job. Backend, API, database, ranking: none.
