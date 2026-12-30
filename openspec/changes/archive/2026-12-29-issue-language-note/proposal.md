## Why

In some recommended projects most issues are written in Chinese: 3 of the 40 projects in the measured pool, all with the label "Strong". A user who does not read Chinese learns it only after opening them.

## What Changes

- The card and the detail page say "Many issues are written in Chinese" when it is so.
- It is found from the scripts in the stored issue titles. No request, no AI, no effect on the ranking: for a user who reads the language it is good news.

Not included: languages in Latin script (Spanish, German), and a filter.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `issue-ingestion`: how the language is found and stored.
- `recommendations-view`: the note on the card and the detail page.

## Impact

- Backend: a small pure module in `services/issues/`, `services/repositories/analysis.py`, one field on `Repository` (one migration), `recommendations/serializers.py`.
- API: `issue_language` for recommendations (additive); generated types.
- Existing projects get the value at their next issue refresh (6 hours, when a user with a session has them).
