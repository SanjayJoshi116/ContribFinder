## ADDED Requirements

### Requirement: Status of a standalone analysis
The sync status SHALL include the user's latest profile analysis that ran outside a sync, or null. While it is active the dashboard SHALL show that the profile is being analyzed, and when it ends the dashboard SHALL show the new profile without a reload. A failed analysis SHALL be reported on the dashboard until a later sync completes.

#### Scenario: Choice saved
- **WHEN** the user saves a changed choice of repositories
- **THEN** the dashboard shows that the profile is being analyzed, then the new skills

#### Scenario: Saved twice
- **WHEN** the user saves again while the first analysis is running
- **THEN** the dashboard follows the second analysis too and ends with the profile of the second choice

#### Scenario: Analysis fails
- **WHEN** the analysis ends as FAILED
- **THEN** the dashboard says that the profile could not be updated

### Requirement: Follow-up of a job that lost its worker
A job that ends as FAILED `worker_lost` SHALL start what it owes: the same job again when that was requested while it ran, or the analysis of a choice of repositories that waited for a sync.

#### Scenario: Sync lost with a waiting choice
- **WHEN** a choice was saved during a sync, and the sync ends as `worker_lost` before its analysis
- **THEN** an analysis of the stored data starts

## MODIFIED Requirements

### Requirement: Discovery after profile changes
When a profile sync completes, or a standalone profile analysis completes, the system SHALL start a repository discovery job for that user in the background. If a discovery job is already active for the user, no second job SHALL be created. When a standalone analysis completes while a discovery job has started and not ended, that job SHALL run again once it ends, so the candidates reflect the new profile. A failed sync or analysis SHALL NOT start discovery. Starting discovery SHALL NOT change the outcome of the sync or analysis job.

#### Scenario: Sync completes
- **WHEN** a user's profile sync ends as COMPLETED
- **THEN** a repository discovery job for that user exists in PENDING or a later state

#### Scenario: Sync fails
- **WHEN** a user's profile sync ends as FAILED
- **THEN** no repository discovery job is started for it

#### Scenario: Discovery already active
- **WHEN** a re-analysis completes while the user's discovery job is RUNNING
- **THEN** no second discovery job is created while it runs, and one starts when it ends
