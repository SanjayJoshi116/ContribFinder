## ADDED Requirements

### Requirement: Optional sync steps
The languages, dependencies and contributions steps SHALL be optional. When a GitHub failure other than a rejected token would end the job during one of them (the attempts are used up, the required wait exceeds the maximum, or the error is not retryable), the system SHALL record the step as skipped together with the error code, SHALL skip the remaining optional steps without sending further GitHub requests, and SHALL run the analysis on the stored data. Data already stored for those steps, by this sync or an earlier one, SHALL be kept. A failure of the profile or repositories step, a rejected token and an internal error SHALL still fail the job.

#### Scenario: Rate limited during languages
- **WHEN** a new user's sync stored 40 repositories, read the languages of 25, and then meets a rate limit whose wait exceeds the maximum
- **THEN** the languages, dependencies and contributions steps are skipped, no further GitHub request is sent, and the user has a profile built from the 40 repositories and the 25 language breakdowns

#### Scenario: Earlier data kept
- **WHEN** the contributions step cannot finish and an earlier sync linked `pallets/flask` as contributed
- **THEN** the link is kept and still counts for the profile

#### Scenario: Token rejected in an optional step
- **WHEN** GitHub answers a manifest request with 401 and no newer token exists
- **THEN** the job moves to FAILED with error code `github_auth_invalid` and no analysis runs

### Requirement: Unreadable manifests recorded
A repository whose manifests cannot be read during a sync SHALL keep its previous dependencies and SHALL be recorded in the job metadata as skipped, as for languages.

#### Scenario: Blocked repository contents
- **WHEN** the file listing of one repository answers 451
- **THEN** its stored dependencies are kept, the job metadata lists it as skipped for dependencies, and the sync completes

## MODIFIED Requirements

### Requirement: Transient failure handling
The system SHALL repeat a request once, after a short pause, when it times out, loses its connection or gets a GitHub 5xx response without a `Retry-After` header. The repeat SHALL NOT use one of the job's attempts and SHALL also happen when no worker is configured. When the repeat fails too, the system SHALL retry the job with exponential backoff, up to a configured number of attempts. A rate-limited request SHALL NOT be repeated this way. After the attempts are used up, the job SHALL fail with a safe error code, unless the failing step is optional ("Optional sync steps"). Completed steps SHALL NOT be re-fetched on retry.

#### Scenario: Temporary GitHub outage
- **WHEN** the repositories request returns 502 twice and succeeds in the job's next attempt
- **THEN** the job retries after a backoff delay and completes, with the attempt count reflecting the retry

#### Scenario: Persistent failure
- **WHEN** GitHub keeps returning 503 to the repositories request for every attempt
- **THEN** the job moves to FAILED with error code `github_unavailable` after the configured number of attempts

#### Scenario: Single failed request
- **WHEN** one languages request times out and its repeat succeeds
- **THEN** the sync continues without moving to RETRYING, and its attempt count does not change

### Requirement: Rate-limit handling
The system SHALL respect GitHub's primary and secondary rate limits. A 403 or 429 SHALL count as a rate limit when it has a `Retry-After` header, when `X-RateLimit-Remaining` is 0, when it is a 429, or when GitHub's error message says that a secondary rate limit (or abuse detection) was triggered. Only a 403 that matches none of these SHALL count as forbidden. When GitHub signals that a limit was hit, the system SHALL stop requesting, wait until the time GitHub gives (`Retry-After`, or the rate-limit reset time, or GitHub's documented minimum wait of one minute when neither is given), capped at a configured maximum, and then resume the sync without repeating completed steps. It SHALL NOT retry immediately in a loop, and it SHALL NOT treat a rate-limited request as missing or forbidden data.

#### Scenario: Secondary rate limit with Retry-After
- **WHEN** GitHub answers a sync request with 403 or 429 and `Retry-After: 60`
- **THEN** the job moves to RETRYING, makes no further GitHub requests for at least 60 seconds, then resumes and completes the remaining steps

#### Scenario: Secondary rate limit without Retry-After
- **WHEN** GitHub answers with 403, `X-RateLimit-Remaining: 4000`, no `Retry-After`, and a message saying a secondary rate limit was exceeded
- **THEN** the request is treated as rate limited: the job moves to RETRYING with a wait of at least 60 seconds, and no data is dropped or recorded as skipped for it

#### Scenario: Primary rate limit exhausted
- **WHEN** GitHub answers with 403, `X-RateLimit-Remaining: 0` and a reset time 10 minutes ahead
- **THEN** the job moves to RETRYING and resumes no earlier than the reset time

#### Scenario: Wait exceeds maximum
- **WHEN** a request of the profile or repositories step needs a wait above the configured maximum retry delay
- **THEN** the job moves to FAILED with error code `github_rate_limited`

#### Scenario: Forbidden without rate-limit signals
- **WHEN** GitHub answers with 403, requests remaining, no `Retry-After`, and a message that does not mention a rate limit
- **THEN** the request counts as forbidden

#### Scenario: Wait exceeds maximum in an optional step
- **WHEN** a contributions request needs a wait above the configured maximum retry delay
- **THEN** the step is skipped as described in "Optional sync steps" and the job completes
