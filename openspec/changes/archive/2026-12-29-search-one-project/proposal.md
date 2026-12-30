## Why

A user who already has a project in mind cannot ask whether it suits them. The search refuses `owner/name` and GitHub addresses, and a project outside the star limits is not found by its name either.

## What Changes

- The search box also takes one project, as `owner/name` or as its GitHub address.
- The answer is the usual match with its reasons, or in words why ContribFinder does not recommend this project: for example archived, no license, or no match with the profile.
- The same job, cooldown and page as today. The recommendations and the pool stay unchanged.

Not included: saving or dismissing the project from the search page; several projects at once.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `keyword-search`: a project as input, its answer, and the page.
- `github-data-sync`: private repositories are refused, whatever the token may read.

## Impact

- Backend: `services/keyword_search/{query,service}.py`, one field on `KeywordSearch` (one migration), `recommendations/{search_api,serializers}.py`.
- API: the start accepts more input; `outcome` in the answer (additive); generated types.
- GitHub: one lookup and at most one analysis instead of up to 20.
