## Why

27 of the 40 projects in the measured pool have issue templates in `.github/ISSUE_TEMPLATE`, but the app says "No" for 24 of them: GitHub's community profile reports only the old single file. The detail page also says that a contributing guide exists without linking it, although GitHub already sends the address.

## What Changes

- Issue templates are also looked for in `.github/ISSUE_TEMPLATE`.
- The detail page links the contributing guide of the project.
- **Can slightly change what users are recommended**: issue templates count 0.1 within a signal that weighs 0.05. The scoring configuration stays the same; only a wrong fact is corrected.

Not included: templates an organization keeps for all its projects; reading rules out of the guide (too often wrong, see `ideas.md`).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repository-analysis`: where issue templates are found, and the stored address of the guide.
- `recommendations-view`: the link on the detail page.

## Impact

- Backend: `services/github/client.py`, `services/repositories/analysis.py`, one field on `Repository` (one migration), `recommendations/serializers.py`, `check_github_api`.
- GitHub: at most one more request per project and week, only when the community profile reports no template.
- API: `contributing_url` in the recommendation detail (additive); generated types.
- Existing projects get both facts at their next weekly community refresh.
