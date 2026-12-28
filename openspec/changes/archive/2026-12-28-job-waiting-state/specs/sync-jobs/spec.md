## ADDED Requirements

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
