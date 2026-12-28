## Context

`load` streams every feedback event with one query; `build` is pure and settles, per user and repository, which
decisive events were not undone. A contributor link (`UserRepository`) stores when it was first recorded
(`linked_at`, kept by later syncs), the number of merged pull requests and the time of the latest contribution.
Deleting GitHub data deletes links and events together, so a new link never meets an old event.

## Goals / Non-Goals

**Goals:** an honest count from stored data.

**Non-Goals:** attribution, conversion rates, time to contribution.

## Decisions

**D1. The database answers per event.** `load` annotates each event with an `Exists`: a contributor link of the same
user and repository, with a merged pull request, recorded after the event and with its latest contribution after the
event. `Event` gets the answer as one more field. It stays one streamed query, and `build` stays pure.

- Alternative: load the links into a dictionary and compare in `build`. Events carry the repository's name as it was
  at the time, so a renamed project would be missed.

**D2. Both times must be after the event.** `linked_at` alone would count a pull request merged long before and only
stored later. The time of the latest contribution alone would count users who contributed there all along.

**D3. Any positive event that still stands, not the outcome.** The outcome of a project is its latest event. A user
who opens the project again after the merge would lose the count, since that event is after the link. So `build`
looks at every remaining positive event of the version.

**D4. A count per configuration, no share.** Users who never sync again are unknown, not unsuccessful, so a share
would be too low by an unknown amount. Rank and label rows would be too small to read.

## Risks / Trade-offs

- [A user who goes to the project without a click in the app is missed] → The number is a minimum; the text says it.
- [The latest contribution can be a push after a merge from before the event, stored in the same sync] → Rare, and it
  is still a contribution after the feedback.
- [A project recommended under two configurations counts for both] → As the outcomes of the report do.
- [A project the user contributed to long ago is not known when it was beyond the read limit of a sync] → It counts
  only if a new contribution follows the feedback.
