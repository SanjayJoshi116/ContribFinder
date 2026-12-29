## Context

See proposal.md for the motivation. `_contributed_skills` (`services/profiling/collectors.py`) joins a contributed project's languages and topics, and `contribution_skills` gives every one of them `pull_request`, `commit` and `repeated_contribution` evidence.

Constraint: `OWN_REPOSITORY_SOURCES` (`services/matching/features.py`) treats `language`, `topic` and `dependency` evidence as coming from the user's own repositories. The count feeds the reason text "appears in 3 of your repositories".

## Goals / Non-Goals

**Goals:** evidence from a contribution claims no more than the contribution shows.

**Non-Goals:**
- Which languages a pull request touched (`pull-request-language-evidence`).
- Dependencies of contributed projects as evidence.
- Any change to interests, experience thresholds or scoring configurations.

## Decisions

**D1. A new source `contributed_topic`, not `topic`.** With `topic`, a contributed project would count as one of the user's own repositories in the reason texts, which is false. Alternative: keep `topic` and filter by repository ownership wherever sources are read. That puts the rule in several places, and the profile page would still say "Repository topic".

**D2. Default weight 0.30, the same as `topic`.** Both say that a project is about a technology, not that the user used it. The two sources compound, so an own topic plus a contributed one gives 0.51. The weight is configuration and can be raised without code.
- With 0.30 such a skill still reaches `DISCOVERY_MIN_SKILL_CONFIDENCE` (0.30, inclusive), so it can still lead to searches, after better evidenced skills.

**D3. Languages are left to the languages.** A topic whose skill has the catalog category `language` gives no evidence for a contribution. Otherwise a `python` topic would bring back what the 10% share rule left out, and would undo `pull-request-language-evidence`. Tools with a GitHub language but another category (Docker, Jupyter) keep their topic evidence.

**D4. One record per skill and project.** The number of pull requests says nothing more about a topic. The detail is the topic, as for own repositories, and the time is the contribution's.

**D5. No benchmark run decides this.** The benchmark starts from finished skills, so every score on it stays the same. Instead the stored profiles are compared before and after. `analyze()` is a pure function, so both results can be computed without storing anything. The owner decides on that comparison, before release. This departs from the rule for ranking changes and is recorded as such in `CLAUDE_HISTORY.md`.

## Risks / Trade-offs

- [Someone who really works on FastAPI in other people's projects drops from 0.99 to 0.30 for it] → Own repositories with the dependency or topic add to it; the weight is configurable; the comparison (D5) looks for this case.
- [Fewer skills at 0.5 or above can lower the internal experience level, which affects how issue difficulty fits] → Included in the comparison.
- [The comparison has one real profile] → Unit tests cover the other cases; the owner may sign in with further accounts first.

## Migration Plan

1. Deploy with the migration (choices only, no table change).
2. `npm run manage -- reanalyze_profiles` with a worker running. New recommendations follow from the analysis.

A custom `EVIDENCE_WEIGHTS` needs no change: missing sources keep their defaults. Rollback: deploy the previous version and run `reanalyze_profiles` again.
