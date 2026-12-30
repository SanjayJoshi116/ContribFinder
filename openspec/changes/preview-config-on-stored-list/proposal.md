## Why

`evaluate_ranking` says whether a scoring configuration is better on the benchmark, which has six invented developers. What it would do to a real list is seen only after activating it. The owner should see which projects would enter, leave or move, and why, before that.

## What Changes

- A read-only management command `preview_config` ranks one user's stored candidates with two configurations and prints the differences between the two lists.

It gives no verdict: the improvement rule and the activation stay as they are.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `recommendation-evaluation`: the preview command.

## Impact

- Backend: one module in `services/evaluation/`, one command. README and CLAUDE.md §6.
- API, database, frontend, GitHub requests: none.
- Useful from the next new configuration on. Until then it can compare the two stored ones, `v1-deterministic` and `v2-deterministic`.
