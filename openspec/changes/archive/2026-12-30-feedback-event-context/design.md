## Context

`_event` is the one place that writes an event, and has the recommendation and the issue at hand. `Recommendation.signal_scores` holds up to eight numbers between 0 and 1. A stored scoring configuration never changes, so the values can later be read together with its weights.

## Goals / Non-Goals

**Goals:** keep what cannot be recovered later.

**Non-Goals:** using the values in the report or anywhere else; a new action for the guide; events for search results or for projects that are not recommended.

## Decisions

**D1. `signal_scores` (JSON, empty by default), `issue_contribution_type` and `issue_difficulty` (text, blank by default)** on the event, copied in `_event`. An event without a recommendation keeps them empty. They are not read through a foreign key, because recommendation and issue disappear.
Alternative: store only the strongest signal. It saves a few bytes and loses the question of what was missing.

**D2. For every action, also `viewed`.** One rule is simpler than a list of actions, and the row stays small.

**D3. The guide and the saved page send `opened_repository`** through `recordFeedback` with the id of the recommendation. The report asks whether a project led to something; which link was used does not matter for that, and a new action would be one more number to interpret. `ContributingGuideLink` takes the id. A saved project that is not recommended records nothing, as its event would belong to no configuration.

## Risks / Trade-offs

- [The number of `opened_repository` events is not comparable with older ones] → No event is stored yet, and shares count a project once.
- [`undo-keeps-saves` copies an event] → It copies the whole row, so these fields come along whichever change is first.

## Migration Plan

Three additive columns with defaults; the reverse drops them. Older events stay empty.
