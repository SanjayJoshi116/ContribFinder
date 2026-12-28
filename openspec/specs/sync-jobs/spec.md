# sync-jobs Specification

## Purpose

Lets users start and follow background GitHub synchronization without waiting on a long HTTP request. It tracks each job's lifecycle and progress and exposes the synced data and last-sync time to the frontend.
## Requirements
### Requirement: Start a sync
A signed-in user with a connected GitHub account SHALL be able to start a sync. The request SHALL return immediately with the job's ID and status, while the work runs in the background.

#### Scenario: Sync started
- **WHEN** a signed-in user sends `POST /api/v1/profile/sync` with a valid CSRF token and no sync is active
- **THEN** the system responds with HTTP 202 and the new job (ID, status PENDING, steps), and the request does not wait for any GitHub call

#### Scenario: No GitHub account connected
- **WHEN** a signed-in user without a connected GitHub account requests a sync
- **THEN** the system responds with HTTP 409 and error code `github_not_connected`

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

### Requirement: Sync cooldown
A new sync SHALL NOT start within the configured cooldown after the user's last completed sync. The cooldown SHALL NOT apply when that sync skipped an optional step because of a GitHub failure, or when GitHub marked its contribution search as incomplete. The rejection SHALL tell the client when a sync becomes possible.

#### Scenario: Refresh too soon
- **WHEN** the user's last sync completed 1 minute ago, the cooldown is 5 minutes, and the user requests a sync
- **THEN** the system responds with HTTP 429, error code `sync_cooldown`, and a `Retry-After` header of about 240 seconds

#### Scenario: Refresh after an unfinished sync
- **WHEN** the user's last sync completed 1 minute ago but skipped its contributions step because GitHub was unavailable, and the user requests a sync
- **THEN** a new sync starts

#### Scenario: Refresh after an incomplete contribution search
- **WHEN** the user's last sync completed 1 minute ago with a contribution search that GitHub marked as incomplete, and the user requests a sync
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

### Requirement: Initial sync after first sign-in
When a user signs in and has never synced, the system SHALL start a sync automatically. Signing in SHALL NOT wait for that sync.

#### Scenario: First sign-in
- **WHEN** a user completes GitHub sign-in for the first time
- **THEN** a sync job for that user exists in PENDING or a later state, and the sign-in redirect is not delayed by GitHub data fetching

#### Scenario: Returning user
- **WHEN** a user who already has a completed sync signs in again
- **THEN** no new sync is started automatically

### Requirement: Cancellation on disconnect
Disconnecting GitHub SHALL cancel every active job of the user: profile sync, profile analysis, repository discovery and recommendation generation. A cancelled job SHALL make no further GitHub requests. A repository that a cancelled discovery was analyzing SHALL return to the state it had before that analysis started. A cancelled recommendation generation SHALL leave the user's previous recommendations unchanged.

#### Scenario: Disconnect during sync
- **WHEN** the user disconnects GitHub while their sync is RUNNING or RETRYING
- **THEN** the job ends as CANCELLED and no further GitHub requests are made for it

#### Scenario: Disconnect during discovery
- **WHEN** the user disconnects GitHub while their discovery job is analyzing a repository
- **THEN** the discovery job ends as CANCELLED, no further GitHub requests are made for it, and the repository is no longer FETCHING

#### Scenario: Disconnect during recommendation generation
- **WHEN** the user disconnects GitHub while their recommendation generation job is RUNNING
- **THEN** the job ends as CANCELLED and the recommendations stored before it started are unchanged

### Requirement: Synced data endpoints
The system SHALL expose the requesting user's synced GitHub profile, including whether a profile README exists, and a paginated list of the repositories they own with languages and topics. These SHALL be served from stored data without calling GitHub. Repositories linked to the user only as contributor SHALL NOT appear in the repository list. A client SHALL be able to request a page as large as the per-sync repository cap (at least 100), and the dashboard SHALL show every synced repository.

#### Scenario: Profile data
- **WHEN** a signed-in user with a completed sync requests `GET /api/v1/profile/github`
- **THEN** the response contains their stored GitHub profile fields and `has_profile_readme`, and no GitHub request is made

#### Scenario: Repository list
- **WHEN** the user requests `GET /api/v1/profile/repositories`
- **THEN** the response is a paginated list of the repositories they own, each with metadata, languages (with byte counts) and topics, most recently pushed first

#### Scenario: Contributed repositories excluded
- **WHEN** the user owns 2 repositories and is linked to 3 others as contributor
- **THEN** the repository list contains only the 2 owned repositories

#### Scenario: Cap above 100
- **WHEN** the per-sync repository cap is 200 and a user has 150 owned repositories synced
- **THEN** one request with a page size of 200 returns all 150, and the dashboard lists all 150

#### Scenario: Not yet synced
- **WHEN** a user with no completed sync requests `GET /api/v1/profile/github`
- **THEN** the system responds with HTTP 404 and error code `not_synced`

### Requirement: Onboarding progress view
After sign-in, a user without a completed sync SHALL see an onboarding view. It SHALL show per-step progress for every sync step (profile, README, repositories, languages, topics, dependencies, contributions and profile analysis) and update without a page reload until the sync ends, then show the profile page. If the sync fails, the view SHALL show a readable message and a way to retry.

#### Scenario: Onboarding completes
- **WHEN** a newly signed-in user's sync moves from RUNNING to COMPLETED
- **THEN** the onboarding view marks each step, including dependencies, contributions and analysis, as it completes and then shows the profile page

#### Scenario: Onboarding sync fails
- **WHEN** the sync ends as FAILED with `github_auth_invalid`
- **THEN** the view explains that GitHub access must be renewed and offers sign-in again

#### Scenario: Analysis fails during onboarding
- **WHEN** the sync ends as FAILED with `analysis_failed`
- **THEN** the view explains that the profile could not be built from the synced data and offers a retry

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

### Requirement: Recovery of jobs whose worker died
A RUNNING job SHALL record a heartbeat between units of work (each repository, query or step). A RUNNING job with no heartbeat for `SYNC_STALE_AFTER_SECONDS` (default 10 minutes) SHALL be treated as abandoned by a dead worker. A periodic task (every `JOB_RECOVERY_INTERVAL_SECONDS`, default 5 minutes) SHALL move each abandoned job to RETRYING, revoke its claim, and requeue it so that it resumes from its unfinished steps, without waiting for the broker's redelivery. A PENDING or RETRYING job that has not been picked up for `SYNC_STALE_AFTER_SECONDS` plus `GITHUB_MAX_RETRY_DELAY` SHALL be treated as having lost its queued task and SHALL be requeued. A job SHALL be requeued at most once per such waiting period, so recovery does not send the same job again on every run. A job that has used all `SYNC_MAX_ATTEMPTS`, whether it is found abandoned by the recovery task or redelivered by the broker, SHALL end as FAILED with error code `worker_lost` instead of running again. A requeued job that is already running again SHALL NOT be run twice. Redis calls SHALL time out (`REDIS_SOCKET_TIMEOUT`, default 5 seconds) so a stalled connection fails the work instead of blocking a worker.

#### Scenario: Worker restarted mid-discovery
- **WHEN** a discovery job is RUNNING and its worker process is killed
- **THEN** within `SYNC_STALE_AFTER_SECONDS` plus one recovery interval the job is requeued and resumes, and steps already done are not repeated

#### Scenario: Job keeps losing its worker
- **WHEN** an abandoned job has already been attempted `SYNC_MAX_ATTEMPTS` times
- **THEN** the recovery task ends it as FAILED with error code `worker_lost` instead of requeueing it

#### Scenario: Redelivered past the attempt limit
- **WHEN** the broker redelivers a job whose worker crashed and the job has already been attempted `SYNC_MAX_ATTEMPTS` times
- **THEN** the job ends as FAILED with error code `worker_lost` and its work does not run again

#### Scenario: Lost queued task
- **WHEN** a job is PENDING, its task message was lost, and it has waited longer than `SYNC_STALE_AFTER_SECONDS` plus `GITHUB_MAX_RETRY_DELAY`
- **THEN** the recovery task requeues it, the job runs, and the user can start jobs of that type again after it finishes

#### Scenario: Requeued once per waiting period
- **WHEN** the recovery task requeued a job and runs again before the job has waited another full waiting period
- **THEN** it does not requeue that job again

#### Scenario: Live job is left alone
- **WHEN** a RUNNING job recorded a heartbeat within `SYNC_STALE_AFTER_SECONDS`
- **THEN** the recovery task does not requeue it

### Requirement: Job claim fencing
Each time a worker starts running a job (a first run, a retry, a redelivery or a recovery), the job SHALL get a new claim that replaces any earlier one. Only the worker holding the current claim SHALL be able to record a heartbeat, save progress, write the user's data, schedule a retry or finish the job. A worker whose claim was replaced SHALL stop at its next heartbeat or write, SHALL write nothing further, and SHALL NOT start a follow-up job.

#### Scenario: Slow worker loses its claim
- **WHEN** a RUNNING job stops sending heartbeats for longer than `SYNC_STALE_AFTER_SECONDS`, another worker reclaims it, and the first worker then resumes
- **THEN** the first worker's next heartbeat or write is refused, it stops without writing data, and only the second worker can complete the job

#### Scenario: Only one follow-up
- **WHEN** two workers held claims on the same sync job one after the other and both reach the end of their work
- **THEN** the job is completed once and at most one discovery job is started after it

### Requirement: No inline retries without a worker
When background work runs inline because no broker is configured, an error that would otherwise be retried after a countdown SHALL NOT be retried immediately. The job SHALL instead end as it would after its last attempt: as FAILED with that error code (for example `github_rate_limited` or `github_unavailable`), or, in an optional sync step, with that step skipped. The single short repeat of a failed request (`github-data-sync` "Transient failure handling") is not such a retry.

#### Scenario: Rate limited without Redis
- **WHEN** `REDIS_URL` is empty and the first request of a sync hits a GitHub rate limit
- **THEN** the job ends as FAILED with error code `github_rate_limited` after one GitHub request, and no request is repeated without waiting

### Requirement: Data versions endpoint
The system SHALL provide, for the requesting user only, when each area of their derived data last changed, as a time or null when the area holds no data:
- `github`: the end of their last finished sync, completed or failed (a failed sync may already have stored GitHub data);
- `profile`: the time their developer profile was last analyzed;
- `recommendations`: the latest of the end of their last completed recommendation generation and the newest stored data time (metadata, README, community files, dependencies, activity, issues) of any repository they have a recommendation or a saved entry for, and the time of their latest save, unsave, dismissal or restore.

The endpoint SHALL read stored data only: it SHALL NOT call GitHub, start a job or change any row. It SHALL require authentication like every other endpoint and SHALL appear in the OpenAPI schema.

#### Scenario: Versions of a synced user
- **WHEN** a signed-in user whose last sync completed at 10:00, whose profile was analyzed at 10:01 and whose last generation completed at 10:03 requests `GET /api/v1/sync/versions`, and no recommended or saved repository has newer data
- **THEN** the response is `github` 10:00, `profile` 10:01 and `recommendations` 10:03

#### Scenario: Repository refreshed after the generation
- **WHEN** the backend refreshes the issues of a repository the user has a recommendation for at 10:20, after their last generation completed at 10:03
- **THEN** `recommendations` is 10:20, and `github` and `profile` are unchanged

#### Scenario: Analysis without a generation
- **WHEN** the user's profile is re-analyzed at 11:00 and the discovery that follows fails
- **THEN** `profile` is 11:00 and `recommendations` is unchanged

#### Scenario: Sync failed after storing data
- **WHEN** a sync stores the user's repositories at 10:30 and then fails at 10:31
- **THEN** `github` is 10:31

#### Scenario: Never synced
- **WHEN** a signed-in user who has never synced requests the versions
- **THEN** every area is null

#### Scenario: Another user's data is not counted
- **WHEN** user B's recommended repository is refreshed and user A requests the versions
- **THEN** user A's `recommendations` is unchanged, unless user A also has a recommendation or a saved entry for that repository

#### Scenario: Read only
- **WHEN** the versions are requested
- **THEN** no job is started and no stored row changes

#### Scenario: Dismissal in another tab
- **WHEN** the user's last generation completed at 10:03 and they dismiss a recommended repository at 10:40
- **THEN** `recommendations` is 10:40, and `github` and `profile` are unchanged

### Requirement: Stalled jobs are reported
Every job the API returns (sync, discovery and generation status, and the response that starts a
sync) SHALL carry `stalled`: true when the job is RUNNING and has recorded no heartbeat for
`SYNC_STALE_AFTER_SECONDS`, by the same rule recovery and job starts use to treat a job as
abandoned by a dead worker; false otherwise. Reading a status SHALL NOT change the job: recovery
still resumes it, and a new start still ends it as FAILED `worker_lost` and starts another.

#### Scenario: Worker died mid-sync
- **WHEN** a sync job is RUNNING with no heartbeat for longer than `SYNC_STALE_AFTER_SECONDS` and the user requests `GET /api/v1/sync/status`
- **THEN** the job is returned with status RUNNING and `stalled: true`, and the job row is unchanged

#### Scenario: Live job
- **WHEN** a RUNNING job recorded a heartbeat within `SYNC_STALE_AFTER_SECONDS`
- **THEN** it is returned with `stalled: false`

#### Scenario: Not running
- **WHEN** the job is PENDING, RETRYING, COMPLETED, FAILED or CANCELLED, however old
- **THEN** it is returned with `stalled: false`

#### Scenario: Starting over a stalled sync
- **WHEN** the latest sync is stalled and the user starts a sync outside the cooldown
- **THEN** the stalled job ends as FAILED `worker_lost` and a new job is returned with HTTP 202

### Requirement: Follow-up job visible with the completion
A job's follow-up (discovery after a completed sync or analysis, a generation after a completed
discovery, the generation rerun requested while a generation ran) SHALL become visible in the same
committed state as the job's completion: a status read that sees the job finished SHALL also see
its follow-up job, when one was started. A follow-up that fails to start SHALL NOT change the
job's outcome, and the follow-up's queued task SHALL be sent only after that state is committed.

#### Scenario: Discovery visible with the completed sync
- **WHEN** a sync ends as COMPLETED and starts a discovery run
- **THEN** no read of the user's jobs sees the sync COMPLETED without the new discovery job

#### Scenario: Follow-up fails to start
- **WHEN** starting the discovery after a completed sync raises an error
- **THEN** the sync stays COMPLETED and the error is logged

### Requirement: A refused task send never fails committed work

When the broker refuses a background task after the work that queued it has been committed, the
request or task that queued it SHALL still succeed, the refusal SHALL be logged, and a PENDING job
left without its task SHALL be re-sent by job recovery. Job recovery SHALL continue with the
remaining jobs when the broker refuses one of them. Errors other than a broker refusal SHALL NOT
be hidden by this rule.

#### Scenario: Sync started while the broker is down

- **WHEN** a signed-in user starts a sync and the broker refuses the task
- **THEN** the endpoint answers as for a started sync, the job is PENDING, the refusal is logged,
  and job recovery re-sends the job once the waiting period has passed

#### Scenario: Restore while the broker is down

- **WHEN** a user restores a dismissed repository and the broker refuses the generation task
- **THEN** the restore succeeds and the dismissal is gone, and the PENDING generation job is
  re-sent by job recovery

#### Scenario: Recovery past a refused send

- **WHEN** job recovery requeues three jobs and the broker refuses the second
- **THEN** the first and third are sent, the second is logged as not queued, and the recovery
  run completes

#### Scenario: Database error while starting a job

- **WHEN** starting a job fails with a database error
- **THEN** the error is raised, not logged as a refused send

### Requirement: Unexpected job failures keep their traceback

When a tracked job, a token revocation or a repository refresh fails for good with an unexpected
error (not a GitHub failure, a typed job error or an expected refusal), the log record SHALL be
at error level and include the traceback. Expected final failures SHALL be logged at warning
level without a traceback. Log records SHALL NOT include tokens or other secrets.

#### Scenario: Bug in a sync job

- **WHEN** a sync job raises an unexpected exception on its last attempt
- **THEN** the job ends FAILED with `internal_error` and the log record is at error level with
  the traceback

#### Scenario: GitHub unavailable

- **WHEN** a job fails for good with `github_unavailable`
- **THEN** the log record is at warning level and has no traceback

#### Scenario: GitHub refuses a revocation

- **WHEN** a token revocation fails for good because GitHub refuses it
- **THEN** the log record is at warning level, has no traceback and contains no token

### Requirement: Resume after signing in again
When a user signs in and their latest sync or latest discovery failed because GitHub access was refused, the system SHALL start a sync, whatever the cooldown. Signing in SHALL NOT wait for it or fail because of it. After any other failure no sync SHALL be started by signing in.

#### Scenario: Access was revoked
- **WHEN** a user's last sync failed with `github_auth_invalid` and they sign in again
- **THEN** a new sync is started, and the dashboard shows its progress instead of the old failure

#### Scenario: Discovery was refused
- **WHEN** the last sync completed two minutes ago, its discovery failed with `github_auth_invalid`, and the user signs in again
- **THEN** a new sync is started despite the cooldown

#### Scenario: Other failure
- **WHEN** a returning user's last sync failed with `github_unavailable`
- **THEN** signing in starts no sync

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

### Requirement: Time and reason of a wait
Every job the API returns SHALL carry `retry_at`, a time or null. For a job that is RETRYING after a
failure it SHALL be the time the next attempt is due, and the job's error code SHALL name that failure.
For a job that ended as FAILED because of a GitHub rate limit it SHALL be the time from which GitHub
accepts requests again, as GitHub reported it. For every other job, a job requeued after its worker died
included, it SHALL be null. When an attempt starts, the time and the error code of the earlier attempt
SHALL be cleared. The time SHALL be information only: it SHALL NOT refuse or delay a start the user asks
for.

#### Scenario: Short rate limit
- **WHEN** a sync hits a rate limit that ends in 5 minutes, at 14:05
- **THEN** the job is RETRYING with error code `github_rate_limited` and a `retry_at` of 14:05 or a few seconds later

#### Scenario: GitHub does not answer
- **WHEN** a discovery gets 503 from GitHub and is retried after a backoff
- **THEN** the job is RETRYING with error code `github_unavailable` and `retry_at` is the end of the backoff

#### Scenario: Long rate limit
- **WHEN** a sync hits a rate limit that ends in 40 minutes, longer than the maximum retry delay
- **THEN** the job ends as FAILED with `github_rate_limited` and `retry_at` is 40 minutes later

#### Scenario: Next attempt starts
- **WHEN** the retried job is running again
- **THEN** its `retry_at` is null and its error code is empty

#### Scenario: Worker died
- **WHEN** recovery requeues a job whose worker died
- **THEN** the job is RETRYING with a null `retry_at` and an empty error code

#### Scenario: Cancelled while waiting
- **WHEN** the user disconnects GitHub while a job is RETRYING
- **THEN** the job is CANCELLED with a null `retry_at` and an empty error code

### Requirement: Jobs nobody picks up are reported
Every job the API returns SHALL carry `waiting`: true when the job was due to run more than one minute
ago and no worker has taken it, false otherwise. A PENDING job is due when it is created; a RETRYING job
is due at its `retry_at`, or when it was requeued if it has none. Reading a status SHALL NOT change the
job, and a start request SHALL still return the waiting job instead of creating another one.

#### Scenario: No worker running
- **WHEN** a sync was started two minutes ago and no worker is running
- **THEN** the job is returned as PENDING with `waiting: true`

#### Scenario: Just started
- **WHEN** a sync was started 10 seconds ago and is still PENDING
- **THEN** it is returned with `waiting: false`

#### Scenario: Waiting for its next attempt
- **WHEN** a RETRYING job is due in 5 minutes
- **THEN** it is returned with `waiting: false`

#### Scenario: Next attempt not picked up
- **WHEN** a RETRYING job was due two minutes ago and no worker has taken it
- **THEN** it is returned with `waiting: true`

#### Scenario: Running or finished
- **WHEN** a job is RUNNING, COMPLETED, FAILED or CANCELLED
- **THEN** it is returned with `waiting: false`

### Requirement: Progress of the running step
Every job the API returns SHALL carry `progress`: the number of units done and the total of the step that is
running, or null. It SHALL be given for these steps of a RUNNING job, once the step knows its total and the
total is not zero:
- of a sync: languages and dependencies (repositories) and contributions (repositories contributed to);
- of a discovery: search (searches; a search that GitHub refused counts as done) and analysis (projects
  chosen for this run).

For every other step, status and job type it SHALL be null. The number done SHALL never exceed the total, and
a resumed step SHALL continue its count. Only the two numbers SHALL be exposed, never names, IDs or other
internal metadata.

#### Scenario: Languages being read
- **WHEN** a sync of 40 repositories has read the languages of 12
- **THEN** its job is returned with a progress of 12 done out of 40

#### Scenario: Discovery analyzing
- **WHEN** a discovery chose 60 projects to analyze and has finished 25
- **THEN** its job is returned with a progress of 25 done out of 60

#### Scenario: Refused search
- **WHEN** a discovery planned 20 searches, ran 7 and GitHub refused 1
- **THEN** the progress is 8 done out of 20

#### Scenario: Step without units
- **WHEN** a sync is reading the profile README
- **THEN** the progress is null

#### Scenario: Total not known yet
- **WHEN** the contributions step has started but has not yet found the repositories
- **THEN** the progress is null

#### Scenario: Resumed step
- **WHEN** a discovery is retried after analyzing 25 of 60 projects
- **THEN** its progress continues from 25 out of 60

#### Scenario: Finished job
- **WHEN** a job is COMPLETED or FAILED
- **THEN** its progress is null
