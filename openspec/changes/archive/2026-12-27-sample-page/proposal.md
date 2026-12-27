## Why

A visitor sees one sentence and a button that asks for access to their GitHub account. Nothing shows
what they get for it. A sample of real output (a match label with its reasons) answers that before
they sign in.

## What Changes

- A public page `/sample`: a made-up developer, their skills, and five matches with labels,
  technologies and reasons. It is marked as a sample throughout.
- A "See a sample" link on the sign-in page, and a sign-in button on the sample page.
- The content comes from a benchmark persona, ranked by the same code as real recommendations. A
  command writes it to a file in the frontend, and a test fails when that file is out of date.

Not included: looking up a real person by username (they did not ask for it), a public API, links to
the sample projects (they do not exist), saving or hiding, and issue or detail pages.

## Capabilities

### New Capabilities

- `sample-page`: what the public sample shows, how it is marked, and where its content comes from.

### Modified Capabilities

None.

## Impact

- Backend: `services/evaluation/sample.py` and a command. Reads the benchmark; writes no database row.
- Frontend: a route, `features/sample/` with the generated JSON, a link on `LandingPage`; the
  properties of `MatchSummary` are narrowed to what it reads.
- No API, migration, dependency or ranking change. Nothing is stored about visitors.
- A later change of the sample's scoring configuration or persona must rewrite the file.
- Independent of the other changes.
