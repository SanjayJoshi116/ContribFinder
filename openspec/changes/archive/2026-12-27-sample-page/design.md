## Context

Benchmark personas hold skills, interests and candidate projects, all invented. `rank_pool` and
`explain.reasons` are pure and already run on them in the evaluation. Checked on 2026-12-26 with
`v2-deterministic`: the persona `dev-django` gives ten matches (four strong, five good, one partial)
with natural reasons, such as "Uses Django, which appears in 6 of your repositories".

## Goals / Non-Goals

**Goals:** the sample cannot drift from what the product really says; no public endpoint.

**Non-Goals:** a tour, or a copy of the whole dashboard.

## Decisions

**D1. A generated file, not an endpoint.** The content is the same for everyone, so a request adds
load and failure states for nothing. `export_sample` writes
`apps/frontend/src/features/sample/sample.json` through `core.reports.write_json`.

**D2. Generated, not written by hand.** Handwritten reasons would promise wording that the product
does not use. A backend test compares the committed file with a fresh run, like the ranking baseline.

**D3. Persona `dev-django`, configuration `v2-deterministic`, five matches:** the best three, then the
best good one and the best partial one, in rank order. The version is named in the code, not taken
from the active one, so that activating a configuration does not break the test. Rewriting the sample
belongs to the steps after an activation.

**D4. Benchmark names keep only the project part.** The owner in the benchmark is `bench`, which may
be a real account on GitHub, so it is neither shown nor linked.

**D5. Reuse `MatchBadge` and `MatchSummary`.** The whole card needs an id, save, dismiss and links, so
the page has its own small wrapper. `MatchSummary` takes only the fields it reads, and the compiler
checks the JSON against them. The generated file is excluded from Prettier.

**D6. The skills are a plain list of names.** Real skill bars open to evidence, which a persona does
not have.

## Risks / Trade-offs

- [A visitor takes the projects for real ones] → The words in the heading and before the matches, and
  no links.
- [Every change of reason wording needs the file rewritten] → One command, named in the failing test.
