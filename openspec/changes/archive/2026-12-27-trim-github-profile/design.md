## Context

The web client is the only known user of the API and is released together with the backend. CLAUDE.md
§8: the contract version changes only on breaking API changes. This is the first one.

## Goals / Non-Goals

**Goals:** store and return only what has a purpose.

**Non-Goals:** removing `public_repos`, reviewing the fields stored for repositories.

## Decisions

**D1. Drop the columns, do not empty them.** An unused column would invite a new use without a decision.
The migration can be reversed: the columns come back empty, and the next sync of the old code fills
them.

**D2. OpenAPI version 2.0.0, path unchanged.** A second path prefix would mean serving both for one
client that never read the fields. The number still tells any other reader of the schema that
something was removed.

**D3. No deprecation period,** for the same reason. A web page that is open during the release never
reads the fields.

## Risks / Trade-offs

- [The old backend cannot write after the migration] → As for every dropped column: stop the old
  processes, migrate, start the new ones. README's update steps already do it in this order; check.
- [A later feature wants one of the values] → A sync brings it back within one refresh.
