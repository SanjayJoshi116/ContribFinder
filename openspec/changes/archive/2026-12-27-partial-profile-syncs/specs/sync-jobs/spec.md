## MODIFIED Requirements

### Requirement: Sync cooldown
A new sync SHALL NOT start within the configured cooldown after the user's last completed sync. The cooldown SHALL NOT apply when that sync skipped an optional step because of a GitHub failure. The rejection SHALL tell the client when a sync becomes possible.

#### Scenario: Refresh too soon
- **WHEN** the user's last sync completed 1 minute ago, the cooldown is 5 minutes, and the user requests a sync
- **THEN** the system responds with HTTP 429, error code `sync_cooldown`, and a `Retry-After` header of about 240 seconds

#### Scenario: Refresh after an unfinished sync
- **WHEN** the user's last sync completed 1 minute ago but skipped its contributions step because GitHub was unavailable, and the user requests a sync
- **THEN** a new sync starts

### Requirement: Job lifecycle and progress
Each sync job SHALL move through PENDING → RUNNING → COMPLETED, or into FAILED, RETRYING or CANCELLED. It SHALL record start time, completion time, attempt count, a machine-readable error code on failure, and per-step status for the steps profile, readme, repositories, languages, topics, dependencies, contributions and analysis, in that order. Each step's status SHALL be pending, running, done, not_found, skipped or failed. Jobs created before the dependencies, contributions and analysis steps existed SHALL still be readable, and a missing step SHALL be reported as pending. A job of any type that ends as FAILED or CANCELLED, by its worker, by recovery, by expiry or by cancellation, SHALL have no step left `running`: every running step SHALL become `failed`, and other steps SHALL keep their status.

#### Scenario: Successful job
- **WHEN** a sync runs to completion
- **THEN** the job status is COMPLETED, every step is done, not_found or skipped, and the start and completion times are set

#### Scenario: Failed job keeps partial progress
- **WHEN** the repositories step fails permanently after the profile and README steps completed
- **THEN** the job status is FAILED with an error code, the profile and README steps stay done, the repositories step is failed, and the data from completed steps is kept

#### Scenario: Analysis failure
- **WHEN** every GitHub step completes but the analysis step fails
- **THEN** the job status is FAILED with error code `analysis_failed`, the analysis step is failed, the synced GitHub data is kept, and the previous developer profile is unchanged

#### Scenario: Cancelled mid-step
- **WHEN** the user disconnects GitHub while the repositories step of their sync is running
- **THEN** the job is CANCELLED, the repositories step is failed, and no step is reported as running

#### Scenario: Optional step gives up
- **WHEN** the dependencies step still fails with a GitHub error on the job's last attempt
- **THEN** the dependencies and contributions steps are skipped, the analysis step is done, and the job status is COMPLETED

### Requirement: Sync status endpoint
The system SHALL provide the user's most recent sync job and the time of their last successful sync. It SHALL also provide a summary of what the last successful sync read: how many repositories, manifest sets and contributed repositories were found and read, how many repositories could not be read, whether GitHub's list was cut off, and which steps did not finish. The summary SHALL be null when there is no successful sync or when it did not record these numbers. The job's internal metadata SHALL NOT be exposed. The endpoint SHALL expose only the requesting user's jobs.

#### Scenario: Status during a sync
- **WHEN** a signed-in user requests `GET /api/v1/sync/status` while their sync is RUNNING with profile done
- **THEN** the response contains the job status RUNNING, the per-step statuses, and the last successful sync time (or null if none)

#### Scenario: Never synced
- **WHEN** a user who has never synced requests the status
- **THEN** the response has no current job and a null last successful sync time

#### Scenario: Another user's jobs are not visible
- **WHEN** user A requests the status
- **THEN** no job belonging to user B is returned

#### Scenario: Summary of a capped sync
- **WHEN** the user owns 240 repositories, the cap is 100, and the languages of 2 could not be read
- **THEN** the summary reports 240 repositories in total, 100 read and 2 unreadable

#### Scenario: Sync from before the summary existed
- **WHEN** the user's last successful sync did not record these numbers
- **THEN** the summary is null and the rest of the response is unchanged

### Requirement: No inline retries without a worker
When background work runs inline because no broker is configured, an error that would otherwise be retried after a countdown SHALL NOT be retried immediately. The job SHALL instead end as it would after its last attempt: as FAILED with that error code (for example `github_rate_limited` or `github_unavailable`), or, in an optional sync step, with that step skipped. The single short repeat of a failed request (`github-data-sync` "Transient failure handling") is not such a retry.

#### Scenario: Rate limited without Redis
- **WHEN** `REDIS_URL` is empty and the first request of a sync hits a GitHub rate limit
- **THEN** the job ends as FAILED with error code `github_rate_limited` after one GitHub request, and no request is repeated without waiting
