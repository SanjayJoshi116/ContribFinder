## Why

A card shows the three reasons that add most to the score, and those are nearly always the same kinds: 22 of 40 cards of the one real list show skill, language and activity, in that order. Skill and language both name the main language, activity is in the card's footer again, and the reason about matching issues (27 projects, place 4 to 7) is on no card. So the cards hardly tell the projects apart.

## What Changes

- The card shows three reasons that differ: the strongest one about the fit, the matching issues, then an interest, a framework or the project's openness. Other reasons only fill up.
- The reason about matching issues is the link to them. The separate count in the footer appears only when that reason is not shown.
- The skill and language reasons no longer name HTML and CSS next to other technologies (19 of 40 skill reasons do today).

Score, order, match label and the full list of reasons on the project page do not change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `recommendations-view`: which reasons a card shows, and one statement about matching issues instead of two.
- `recommendation-explanations`: HTML and CSS in the reason texts.

## Impact

- Frontend: `MatchSummary` and `RecommendationCard` (`features/recommendations`). The search results and the sample page share `MatchSummary`.
- Backend: two texts in `services/ranking/explain.py`; `sample.json` is written again when its texts change.
- API, database, GitHub requests, scoring: none. New texts appear with each user's next generation.
