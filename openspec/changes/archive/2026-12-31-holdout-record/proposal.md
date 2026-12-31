## Why

A holdout is worth something only the first time. Three are used, and only a sentence in the spec says so. `activate_scoring_config` leaves the holdout check to the operator and cannot tell whether it happened. A second look at a used holdout, or none at all, leaves no trace.

## What Changes

- A committed file records each use of a holdout: dataset, configuration, compared with, date, result.
- `evaluate_ranking --record-holdout` writes it and refuses a holdout that was used for another configuration.
- `activate_scoring_config` reads the record, never the holdout, and refuses a configuration without a passed holdout unless forced with a reason.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `recommendation-evaluation`: record of holdout uses, activation.

## Impact

- Backend: `evaluation/holdout-uses.json`, one module in `services/evaluation/`, both commands, `services/ranking/activation.py`. README, CLAUDE.md §6.
- API, database, frontend, ranking: none. Build it before the next scoring configuration.
