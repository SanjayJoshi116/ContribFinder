## Why

`evaluate_ranking` prints 0.966 for the active configuration, which sounds excellent. Not shown: a random order reaches 0.69, the most shared technologies 0.91, and the invented search rank of the data 0.985. Also not shown: without the signal `issue_fit` no metric of any developer changes, so no work on it can ever win. Both were found with throwaway scripts.

## What Changes

- The report gives three simple orders next to the configurations: random, search rank, most shared technologies.
- With an option it leaves out one signal after the other and shows how much changes and for how many developers.

Both are information only. The improvement rule and the activation do not read them.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `recommendation-evaluation`: simple orders and the effect of each signal in the evaluation report.

## Impact

- Backend: `services/evaluation/runner.py` or one small module beside it, the command `evaluate_ranking`. README.
- API, database, frontend, ranking, recorded baselines: none.
