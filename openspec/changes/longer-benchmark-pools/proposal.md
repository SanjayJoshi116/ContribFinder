## Why

The benchmark cannot tell a good ranking from chance. Its pools hold 10 to 12 projects, more than half of them relevant, and four of five metrics look at the first 5 or 10. So a random order reaches Recall@10 of 0.91 and Precision@10 of 0.62, where the best possible is about 0.68. Its projects have 3 known technologies in the middle, real ones 9, so ideas about technologies do not show. Learning goals shape the ranking since 0.12.85, but the data has no field for them. The next ranking change will be judged on this.

## What Changes

- A new persona dataset, `personas-v2`: every developer gets the whole catalog as pool, the projects have as many technologies as real ones, and two more developers have a learning goal. All grades are written before any configuration is evaluated on it.
- The dataset format takes learning goals, and the export includes them.
- `personas-v2` replaces `benchmark-v1` as the selection benchmark while no real developer is judged. `benchmark-v1` and its recorded results stay as a regression test.
- Holdouts added from now on need pools of the same length.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `recommendation-evaluation`: persona benchmark, learning goals in datasets, selection benchmark, later holdouts.

## Impact

- Data: one new file and new entries in `baselines.json`.
- Backend: `services/evaluation/{dataset,runner,export,baseline,sample}.py`, `evaluate_ranking`.
- API, database, frontend: none. No recommendation changes: the active configuration stays.
- Later: `holdout-v4` in the same form, with the next ranking change.
