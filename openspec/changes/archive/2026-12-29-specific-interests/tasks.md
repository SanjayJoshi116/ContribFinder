## 1. Holdout first

- [x] 1.1 Add `holdout-v3` in the benchmark format (at least four new personas, one of them with the interest "Open source" and with candidates that say "open source"), judged before any result on it is looked at, with its loading test

## 2. "Open source" is not used for matching

- [x] 2.1 Add the flag to `InterestDef`, off for `open-source`
- [x] 2.2 Leave such interests out in `repository_interests`, and tests for the signal and the reason
- [x] 2.3 Leave such interests and their topics out of the query plan (interest and topic strategy), with tests

## 3. Contribution weight

- [x] 3.1 Set the default to 0.30 in settings and `.env.example`; tests for one and for two contributed projects

## 4. Check and release

- [x] 4.1 Run `evaluate_ranking` before and after on `benchmark-v1` and `holdout-v3`: an improvement on the first, no regression on the second. Stop and ask the owner otherwise
  - 2026-12-29: `benchmark-v1` NDCG@10 0.9654 to 0.9661, nothing worse; `holdout-v3` every metric unchanged, and 6 projects judged 0 leave the lists
- [x] 4.2 Compare each stored profile before and after, storing nothing: interests, planned searches, recommendations with an interest reason. The owner decides whether 0.30 stays (compared 2026-12-29, design "Context"; owner decided the same day: 0.30 stays)
  - 2026-12-29, one profile: "Databases" and "Scientific computing" disappear; the interest searches become AI / machine learning, data engineering and web development; 18 instead of 28 of 39 candidates share an interest. Open: the owner's decision
- [x] 4.3 Rewrite the baselines (`--write-baseline`); regenerate `/sample` only if `tests/test_sample.py` fails
- [x] 4.4 Run backend tests, lint, format and types
- [x] 4.5 Update `ideas.md`, `CHANGELOG.md`, `features.txt`, versions, `CLAUDE.md` §7 and `CLAUDE_HISTORY.md`; note in the README that `reanalyze_profiles` has to run once
