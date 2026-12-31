## Context

Measured on `benchmark-v1` on 2026-12-31 with `v2-deterministic` (NDCG@10 0.9661):

| Left out | NDCG@10 | Developers with other metrics |
|---|---|---|
| skill | 0.9477 | 5 of 6 |
| activity | 0.9514 | 5 |
| interest | 0.9513 | 4 |
| language | 0.9585 | 2 |
| framework | 0.9371 | 1 |
| difficulty_fit | 0.9449 | 3 |
| openness | 0.9698 | 2 |
| issue_fit | 0.9661 | 0 |

## Goals / Non-Goals

**Goals:** the scale and the blind spots of a dataset, in the report that people read anyway.

**Non-Goals:** a new metric; a gate; choosing weights.

## Decisions

**D1. Simple orders rank the whole pool**, without the relevance gate and the minimum score. They answer "how far does no knowledge get", so they must not borrow the rules of the ranking.

**D2. Random is the mean of 200 orders with a fixed seed.** It costs less than one ranking, because only metrics are calculated.

**D3. Search rank:** by the recorded rank, projects without one last, then by name. When no candidate of the dataset has a rank the row is left out. The report says that in persona datasets this rank was invented by the author of the grades. For an exported developer it is GitHub's own order, and then this row matters most.

**D4. Shared technologies:** the number of a project's technologies the developer has shown, from the same function the ranking uses, with the sources of the first configuration.

**D5. `--signals` sets one weight of the first configuration to 0 at a time** and leaves the others as they are. It prints per signal the difference of each metric and the number of developers with any other metric, and names the signals that change nothing. Eight more evaluations, so it is an option.

**D6. In the JSON report both have their own keys.** They are never part of `reports`, `comparisons` or `baselines.json`.

## Risks / Trade-offs

- [A weight of 0 also lowers the scores against the minimum score] → Said in the output. It shows whether the data reacts, not what the signal is worth.
- [More lines in a long report] → Three rows in the first table.
