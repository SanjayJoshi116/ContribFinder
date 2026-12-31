## Why

`benchmark-v2` will hold the skills, interests and about 40 candidate projects of a real person. The plan to let the judge commit it is older than the public repository (since 2026-11-16): the name is left out, but the rest may point to the person. Today the file would be created untracked in `apps/backend/evaluation/`, so the next `git add` of everything publishes it. And a local file can be missing or damaged: then the evaluation and the activation silently judge on the invented developers instead.

## What Changes

- `benchmark-v2.json` is ignored by git. Its recorded results stay in `baselines.json`, which is committed.
- When results for `benchmark-v2` are recorded but the file is missing, or the file cannot be read, evaluation by default and activation stop with an error instead of using another benchmark.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `recommendation-evaluation`: real developers are not published; a missing or damaged selection benchmark is an error.

## Impact

- `.gitignore`, `services/evaluation/dataset.py`, README "Judging real developers", CLAUDE.md §2 and §6.
- API, database, frontend, ranking: none. Fixes EVL-13. No real developer has been judged yet, so nothing has been published.
