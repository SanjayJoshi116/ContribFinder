## Why

A topic of a user's own repository is skill evidence with a weight of 0.30. The same topic of a project they sent a pull request to counts as pull request evidence, 0.90, and three pull requests add 1.00. A project's topics say nothing about what the user changed, so the profile claims skills it has no evidence for. In the one real profile stored, SQL, FastAPI and SQLAlchemy have a confidence of 0.99 only because one project with 5 merged pull requests lists them as topics.

## What Changes

- Topics of a contributed project become their own kind of evidence, `contributed_topic`, with a configurable weight (default 0.30, as for the user's own topics): one record per skill and project, however many contributions there are.
- Pull request, push and repeated contribution evidence comes only from the project's languages.
- A topic that names a programming language (`python`, `sql`) gives no contribution evidence. The project's languages decide that.
- The profile page names the new evidence: "Topic of a project you contributed to". It never counts as one of the user's own repositories.
- Interests do not change: contributing to a project stays evidence of interest in its subject.
- **Changes what users are recommended**: skill confidence feeds the searches and the ranking. No scoring configuration changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `skill-detection`: which skills a contribution is evidence for; the new evidence source and its weight.

## Impact

- Backend: `services/profiling/collectors.py`, `developers/models.py` (`SkillSource`, one migration that changes choices only), `EVIDENCE_WEIGHTS` in settings and `.env.example`.
- API: one more value of the evidence source in the OpenAPI schema (additive); generated types.
- Frontend: `features/profile/evidence.ts` (labels).
- Stored profiles change at their next analysis: run `reanalyze_profiles` once after the update.
- No GitHub request, no new stored data, no new dependency.
- `pull-request-language-evidence` builds on this change and comes after it.
