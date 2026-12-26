## MODIFIED Requirements

### Requirement: One active sync per user
The system SHALL allow at most one active (PENDING, RUNNING or RETRYING) job per user and job type (profile sync, profile analysis, repository discovery, recommendation generation and keyword search). A start request while one is active SHALL return the active job and SHALL NOT create a second job, except that a keyword search start SHALL be refused, because the active search may be for another keyword. A RUNNING job without a heartbeat for `SYNC_STALE_AFTER_SECONDS` SHALL NOT count as active: starting a job of that type SHALL end it as FAILED with error code `worker_lost` and create a new job. A start that races with another start SHALL return the job that the other start created, even if that job has already finished (a keyword search start is refused instead), and SHALL never fail with a server error.

#### Scenario: Sync already running
- **WHEN** the user requests a sync while their previous sync is RUNNING
- **THEN** the system responds with HTTP 202 and the existing job's ID, and no new job is created

#### Scenario: Stale analysis does not block re-analysis
- **WHEN** a profile analysis job is RUNNING without a heartbeat for longer than `SYNC_STALE_AFTER_SECONDS` and an operator starts re-analysis for that user
- **THEN** the stale job ends as FAILED with error code `worker_lost` and a new analysis job is queued

#### Scenario: Conflicting job finished meanwhile
- **WHEN** two sync requests arrive together, the first creates a job, and that job finishes before the second request reads it back
- **THEN** the second request responds with HTTP 202 and the first request's job in its current status, and does not respond with HTTP 500

#### Scenario: Two keyword searches at once
- **WHEN** two keyword search requests of one user arrive together
- **THEN** one creates a job and the other is refused with HTTP 409 and error code `search_running`
