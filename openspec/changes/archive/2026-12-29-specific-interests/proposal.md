## Why

Two kinds of interest mislead searches and ranking. "Open source" fits every recommended project, yet it is the strongest interest of the one real profile stored (0.70) and a stated reason for 8 of its 39 recommendations. And one pull request to a project gives that project's subject 0.60, more than a topic of the user's own repository (0.50). In the last two discoveries all 6 interest searches went to "Open source" and to two subjects that rest on one such project each; "AI / machine learning", which five of the user's own repositories describe, was never searched.

## What Changes

- "Open source" stays a detected interest and stays on the profile page, but is not used for searches, the interest signal or reasons.
- The default weight of contribution evidence for interests goes from 0.60 to 0.30. With the existing minimum (0.35), one contributed project no longer makes an interest by itself; a second project, or any evidence from the user's own work, still does.
- **Changes what users are recommended.** No scoring configuration changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `interest-detection`: interests that are shown but not used for matching; a contribution weighs less than the user's own work.
- `repository-discovery`: no search for such an interest or its topics.
- `recommendation-engine`: the interest signal ignores such interests.
- `recommendation-evaluation`: `holdout-v3` is added and used; the next change adds `holdout-v4`.

## Impact

- Backend: `services/profiling/taxonomy.py` (one flag on the interest definition), `services/matching/signals.py`, `services/discovery/queries.py`, `INTEREST_EVIDENCE_WEIGHTS` in settings and `.env.example`.
- Evaluation: `baselines.json` is rewritten; a new holdout `holdout-v3`.
- No API change, no migration, no new stored data, no GitHub request.
- Stored profiles change at their next analysis: run `reanalyze_profiles` once.
