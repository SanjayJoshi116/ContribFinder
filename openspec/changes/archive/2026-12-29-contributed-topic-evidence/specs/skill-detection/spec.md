## MODIFIED Requirements

### Requirement: Contribution evidence
The system SHALL record contribution evidence from repositories the user does not own:
- a merged pull request is `pull_request` evidence;
- a public push is `commit` evidence, also after GitHub stops listing it;
- merged pull requests to the same repository reaching a configured count (default 3) are one `repeated_contribution` evidence record.

These records SHALL be attributed only to the catalog languages of the contributed repository, under the same share rule as owned repositories.

Each catalog skill that a topic of the contributed repository maps to SHALL get one `contributed_topic` evidence record for that repository, whatever the number of contributions, naming the topic. A topic that maps to a programming language SHALL provide no evidence. `contributed_topic` evidence SHALL NOT count as the user's own repository anywhere.

Evidence SHALL name the contributed repository, and evidence from pushes SHALL NOT call them recent; the time of the latest one is given. Contributions to a forked repository SHALL provide no evidence. When contribution data is unavailable, analysis SHALL continue without it.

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

#### Scenario: Topic of a contributed project
- **WHEN** the user has 5 merged pull requests to a Python repository with the topic `fastapi`, and no other evidence for FastAPI
- **THEN** FastAPI has one `contributed_topic` evidence record naming that repository and the topic, no pull request or repeated contribution evidence, and with the default weights a confidence of 0.30

#### Scenario: Topic that names a language
- **WHEN** a contributed repository has the topic `sql`, and SQL is 1% of its bytes
- **THEN** the SQL skill gets no evidence from that repository

#### Scenario: Not the user's own repository
- **WHEN** the user's only evidence for FastAPI is the topic of a project they contributed to, and a FastAPI project is recommended
- **THEN** no reason says that FastAPI appears in the user's repositories

### Requirement: Evidence records per skill
Every detected skill SHALL have at least one evidence record. Each record SHALL state its source (readme, language, topic, dependency, commit, pull_request, repeated_contribution or contributed_topic), the supporting repository when there is one, a short factual detail (such as the matched topic, dependency or byte share) and when it was observed. For each skill the system SHALL provide the number of evidence records per source, the number of distinct supporting repositories and the most recent observation date. Evidence text SHALL come only from the data it was computed from.

#### Scenario: Evidence summary
- **WHEN** Python has README evidence, 8 language evidence records and 2 dependency evidence records across 8 distinct repositories
- **THEN** the Python skill reports readme 1, language 8, dependency 2, 8 supporting repositories and the latest observation date among them

### Requirement: Configurable evidence weights
Each evidence source SHALL have a weight between 0 and 1, taken from configuration. The defaults are readme 0.20, topic 0.30, language 0.50, dependency 0.60, commit 0.80, pull_request 0.90, repeated_contribution 1.00 and contributed_topic 0.30. The system SHALL refuse to start if a configured weight is missing or outside 0–1. Each analyzed profile SHALL record the weights it was computed with.

#### Scenario: Invalid weight
- **WHEN** the configured language weight is 1.5
- **THEN** the startup checks report an error and the application does not start

#### Scenario: Weights recorded
- **WHEN** a profile is analyzed with the default weights
- **THEN** the profile records those weights
