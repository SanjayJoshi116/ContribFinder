## MODIFIED Requirements

### Requirement: Feedback report
A management command SHALL report how users acted on recommendations, per scoring configuration
version, from the stored feedback events and their snapshots, without changing any stored data.
It SHALL group events by configuration version and by rank bucket (1–5, 6–10, 11–20, 21 and
below), and SHALL give per group the count of each action (every event) and the number of distinct users.
Saved, opened repository and opened issue SHALL count as positive actions; these and dismissed
SHALL count as decisive actions; viewed, unsaved and undismissed SHALL be counted but be neither.
Shares SHALL count outcomes, not events: each user, repository and configuration version SHALL
have at most one outcome, its latest decisive event that was not undone, where unsaved undoes the
latest save before it and undismissed the latest dismissal before it; the outcome SHALL be
positive or dismissed by that event's action and SHALL fall in that event's rank bucket and match
label. When that event is a dismissal with the reason `already_know`, there SHALL be no outcome: such a
dismissal says that the user knew the project, not that the match was wrong. Per group the report SHALL give the positive share, positive outcomes divided by decisive
outcomes. Per configuration it SHALL give the raw positive share over all its groups and a
position-adjusted share: the mean of its bucket shares weighted by the number of decisive
outcomes per bucket over all configurations in the report, using only the buckets where the
configuration has a share and renormalizing the weights over them, together with its coverage,
the part of the total weight those buckets carry; a configuration with no such
bucket SHALL have no adjusted share and no coverage. Per configuration the report SHALL also give one row per
match label (strong, good, partial) with the same counts, distinct users and positive share, not
adjusted for position, and a calibration verdict: `ordered` when the share of every label that
has one is at least the share of every lower label that has one, `not ordered` naming the first
higher label whose share is below a lower label's, or `not enough data` when fewer than two
labels have a share; a stored label outside these SHALL get its own row after them and SHALL NOT
enter the calibration verdict. A group with fewer decisive outcomes than a minimum
(configurable, default 10) SHALL show its counts but no share and SHALL be left out of the
adjusted share. Events without a configuration version or rank (a rank below 1 counts as none) SHALL be counted on their own
line and left out of every share; events without a match label SHALL be left out of the label
rows only. Per configuration it SHALL also count dismissals by reason (including those without one), and the dismissals without a configuration version or rank SHALL be counted by reason on their own line, a stored reason outside the current choices under its own value; no reason other than `already_know` SHALL change a share. The command SHALL accept a time window in days, the
configuration versions to include and a JSON output file. The report SHALL contain aggregates
only: no user, repository, recommendation or issue identifiers. It SHALL NOT change any ranking.

#### Scenario: Shares per configuration and bucket
- **WHEN** under `v2-deterministic` users saved 12 and dismissed 8 recommendations ranked 1 to 5
- **THEN** the report shows for `v2-deterministic`, ranks 1–5: 12 saved, 8 dismissed, the number of users, and a positive share of 0.60

#### Scenario: Position adjustment
- **WHEN** configuration A has 32 positive of 40 decisive actions at ranks 1–5 and 4 of 10 at ranks 6–10, and configuration B has 8 of 10 at ranks 1–5 and 16 of 40 at ranks 6–10
- **THEN** A's raw positive share is 0.72 and B's 0.48, and both have a position-adjusted share of 0.60 with coverage 1.00

#### Scenario: Partial coverage
- **WHEN** configuration A has a share only at ranks 1–5, which carry 50 of the report's 100 decisive outcomes
- **THEN** A's adjusted share equals its ranks 1–5 share and its coverage is 0.50

#### Scenario: Renamed before the undo
- **WHEN** a user saves a project, the project is renamed on GitHub, and the user removes the save
- **THEN** the save counts for no configuration

#### Scenario: Repeated and undone actions
- **WHEN** under `v2-deterministic` one user opened one recommended repository 6 times, dismissed two others, and saved then unsaved a fourth
- **THEN** the counts show 6 opened, 2 dismissed, 1 saved and 1 unsaved, and the positive share is 1 of 3 decisive outcomes

#### Scenario: Too few actions
- **WHEN** a group has 4 decisive actions and the minimum is 10
- **THEN** it shows its counts, no share, and does not enter the adjusted share

#### Scenario: Events without a recommendation snapshot
- **WHEN** some events have no configuration version or rank
- **THEN** they are counted on a separate line and enter no share

#### Scenario: Aggregates only
- **WHEN** the report is written as JSON
- **THEN** it contains no user, repository, recommendation or issue identifier, and no stored row changes

#### Scenario: Labels in order
- **WHEN** under `v2-deterministic` the positive shares are 0.70 for strong, 0.55 for good and 0.40 for partial recommendations
- **THEN** the report shows the three label rows and the calibration verdict `ordered`

#### Scenario: Labels out of order
- **WHEN** the shares are 0.45 for strong and 0.60 for good
- **THEN** the calibration verdict is `not ordered` and names strong below good

#### Scenario: One label with a share
- **WHEN** only strong recommendations reach the minimum number of decisive actions
- **THEN** the calibration verdict is `not enough data`

#### Scenario: Dismiss reasons per configuration
- **WHEN** under `v2-deterministic` users dismissed 6 recommendations as `inactive`, 3 as `not_my_stack` and 4 without a reason
- **THEN** the report shows those counts for `v2-deterministic`, and its shares are the same as if no reason had been given

#### Scenario: Already known
- **WHEN** under `v2-deterministic` users saved 12 recommendations, dismissed 8 without a reason and dismissed 5 as `already_know`
- **THEN** the positive share is 12 of 20 decisive outcomes, and the counts show 13 dismissed and the reason `already_know` with 5

#### Scenario: Opened, then hidden as known
- **WHEN** a user opens a recommended repository and then dismisses it as `already_know`
- **THEN** it has no outcome; after the user restores it, it has the positive outcome of the opening

#### Scenario: Reason no longer offered
- **WHEN** 2 stored dismissals carry a reason that is no longer one of the choices
- **THEN** the reasons line lists that value with 2 after the current reasons, so the reasons add up to the dismissals
