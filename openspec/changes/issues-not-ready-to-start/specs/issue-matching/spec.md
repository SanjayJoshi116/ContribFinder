## MODIFIED Requirements

### Requirement: Eligible issues
An issue SHALL be eligible for matching only when it is open, not locked, has no assignee, and was updated on GitHub within a configured age (default 365 days), and is ready to start. An issue SHALL NOT be ready to start when:
- GitHub's issue type is "Epic", or a label says that it is a collection of tasks (such as `epic`, `tracking issue`, `metaissue`), that it is blocked, on hold or in progress, or that it was rejected (`duplicate`, `invalid`, `wontfix`); or
- a label says that it waits for triage, information, a reproduction, a discussion or a decision, or that it is stale or inactive, and it has neither the canonical label `good_first_issue` nor `help_wanted`.

These labels SHALL come from a maintained list and SHALL be compared like other labels (case, separators and scope ignored), except under a scope that names a part of the project, such as `area` or `component`: there the value is a topic. `question` SHALL NOT be on it. Ineligible issues SHALL NOT be recommended.

#### Scenario: Assigned issue
- **WHEN** an issue that otherwise matches the developer has an assignee
- **THEN** it is not recommended

#### Scenario: Issue in progress
- **WHEN** an issue labeled `help wanted` also has the label `Status: In Progress`
- **THEN** it is not recommended

#### Scenario: Blocked upstream
- **WHEN** an issue has the label `blocked-upstream`
- **THEN** it is not recommended

#### Scenario: Scope without punctuation
- **WHEN** an issue has the label `C-tracking-issue`, `S-blocked` or `status-in-progress`
- **THEN** it is not recommended

#### Scenario: Collection of tasks
- **WHEN** an issue has GitHub's type "Epic" and no label
- **THEN** it is not recommended

#### Scenario: Component named tracking
- **WHEN** an issue that otherwise matches has the label `area/tracking`
- **THEN** it is eligible

#### Scenario: Waiting for triage
- **WHEN** an issue that otherwise matches has the label `needs triage` and no approachability label
- **THEN** it is not recommended

#### Scenario: Stale but offered
- **WHEN** an issue that otherwise matches is labeled `good first issue` and `stale`
- **THEN** it is eligible

#### Scenario: Question
- **WHEN** an issue that otherwise matches is labeled `question`
- **THEN** it is eligible
