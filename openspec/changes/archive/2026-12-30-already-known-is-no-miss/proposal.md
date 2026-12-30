## Why

The feedback report counts every dismissal against the scoring configuration, also one with the reason "Already know it". That reason rather says that the match was right, so a configuration that finds well-known fitting projects looks worse than it is. There is no feedback stored yet, so changing the rule now breaks no comparison.

## What Changes

- A dismissal with the reason `already_know` counts neither for nor against a configuration. It stays visible in the action counts and the reasons.
- "Not my stack", "Too big", "Inactive" and dismissals without a reason count as before.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `recommendation-evaluation`: which dismissals enter the shares of the feedback report.

## Impact

- Backend: `services/evaluation/feedback_report.py`, the explanation printed by the command.
- Stored data, API, frontend, ranking: none. Reports are computed from the events each time, so the rule also applies to events stored before.
