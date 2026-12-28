## ADDED Requirements

### Requirement: Merged contributions in the feedback report
Per configuration version the feedback report SHALL count the projects that got a contribution after positive
feedback: pairs of user and repository with at least one positive event (saved, opened repository, opened issue) of
that version that was not undone, where the user's stored contributions to that repository were first recorded after
that event, include a merged pull request, and the latest of them happened after that event. Each pair SHALL count
once per configuration version. A project the user was already known to have contributed to when they gave the
feedback SHALL NOT count.

Events without a configuration version or rank SHALL NOT count. The number SHALL NOT change any share or the
calibration verdict. The report SHALL state that the contribution followed the feedback and that this does not show
the feedback caused it. The number SHALL be a total, without user, repository or pull request identifiers.

#### Scenario: Contribution after opening a project
- **WHEN** a user opens a project recommended under `v2-deterministic`, a pull request of theirs is merged there a week later, and their next sync stores it
- **THEN** the report counts 1 for `v2-deterministic`

#### Scenario: Already a contributor
- **WHEN** a sync had stored a contribution to a project before the user saved it, and another pull request is merged later
- **THEN** the project is not counted

#### Scenario: Merged before, stored after
- **WHEN** a pull request was merged before the user saved the project, and only a later sync stored it
- **THEN** the project is not counted

#### Scenario: Pushes only
- **WHEN** the only contribution after the feedback is a push
- **THEN** the project is not counted

#### Scenario: Feedback undone
- **WHEN** the user's only positive event was a save that they undid, and a pull request was merged later
- **THEN** the project is not counted

#### Scenario: Opened again after the contribution
- **WHEN** a user opens a project, a pull request of theirs is merged and stored, and the user opens the project again
- **THEN** the project is counted once

#### Scenario: Shares unchanged
- **WHEN** a project is counted
- **THEN** every share, the position adjustment and the calibration verdict are the same as without the contribution
