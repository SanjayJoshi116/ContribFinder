## MODIFIED Requirements

### Requirement: Contribution evidence
The system SHALL record contribution evidence from repositories the user does not own:
- a merged pull request is `pull_request` evidence;
- a public push is `commit` evidence, also after GitHub stops listing it;
- merged pull requests to the same repository reaching a configured count (default 3) are one `repeated_contribution` evidence record.

Each record SHALL be attributed to the skills of the contributed repository: its catalog languages (under the same share rule as owned repositories) and topics. Evidence SHALL name the contributed repository, and evidence from pushes SHALL NOT call them recent; the time of the latest one is given. Contributions to a forked repository SHALL provide no evidence. When contribution data is unavailable, analysis SHALL continue without it.

#### Scenario: Merged pull request
- **WHEN** the user has one merged pull request to `pallets/flask`, a Python repository
- **THEN** the Python skill has pull request evidence naming `pallets/flask`

#### Scenario: Repeated contribution
- **WHEN** the user has 4 merged pull requests to the same Go repository and the threshold is 3
- **THEN** the Go skill has one repeated contribution evidence record for that repository, in addition to its pull request evidence

#### Scenario: Contribution to a fork
- **WHEN** the user's only contributions are pushes to a forked Rust repository they do not own
- **THEN** no skill or interest gets evidence from that repository

#### Scenario: Contribution data unavailable
- **WHEN** GitHub search returned no usable contribution data for the user
- **THEN** skills are detected from the other sources and analysis completes

#### Scenario: Old push
- **WHEN** the user's only link to a Go repository is 2 pushes from three months ago
- **THEN** the Go skill has commit evidence naming that repository, with the detail "2 pushes" and the date of the latest push
