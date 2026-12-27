## Why

Company, location, website, followers and following are fetched, stored and returned by the API, but
no page shows them and no service reads them. The privacy page has to explain data that has no
purpose. SRS-2 §10 lists them as data the system "may collect", so they can go.

## What Changes

- **BREAKING** `GET /api/v1/profile/github` no longer returns `company`, `location`, `blog`, `followers`
  and `following`.
- The five values are no longer read from GitHub's answer, and the stored ones are deleted.
- The privacy page names only what is kept: name and bio.

Kept: name and bio (shown), login and avatar, account creation date (experience), and the number of
public repositories (staff pages).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `github-data-sync`: the profile values a sync stores.

## Impact

- Backend: `github/models.py` with a migration that drops five columns, `github/serializers.py`,
  `services/github/client.py`, `services/github/sync.py`. Frontend: generated types, test data,
  `PrivacyPage.tsx`.
- The OpenAPI contract version moves from 1.0.0 to 2.0.0; the path stays `/api/v1` (design D2).
- No ranking change. Independent of the other changes.
