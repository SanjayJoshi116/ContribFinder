## ADDED Requirements

### Requirement: Response size limit
The system SHALL stop reading a GitHub response once its decoded body exceeds a configured size (default 10 MB). A README above the configured README size (default 200 KB) SHALL be cut at that size and used. Any other response above the limit SHALL count as unreadable: it SHALL be handled as another non-retryable client error for that resource and SHALL NOT be retried.

#### Scenario: Oversized response for one repository
- **WHEN** the languages response of one of the user's repositories exceeds the limit
- **THEN** that repository keeps its previous languages and is recorded as skipped, and the sync completes

#### Scenario: Compressed body
- **WHEN** a response is small on the wire but unpacks to more than the limit
- **THEN** reading stops at the limit

### Requirement: Contribution sources fail separately
A sync SHALL read merged pull requests and public pushes independently. When the public events cannot be read for a lasting reason (not found, forbidden or another non-retryable client error), the sync SHALL still store the contributions found through pull requests, and SHALL keep the push counts and push-only links stored before. When the pull request search is refused for such a reason, the step SHALL be recorded as skipped and the previous links SHALL be kept. Neither SHALL fail the sync. A rejected token and a rate limit SHALL be handled as for other sync requests.

#### Scenario: Events forbidden
- **WHEN** the public events answer 403 without rate-limit signals, and the user has 2 merged pull requests to `pallets/flask`
- **THEN** `pallets/flask` is linked with 2 merged pull requests and the sync completes

#### Scenario: Known pushes kept
- **WHEN** the public events answer 404 and an earlier sync linked `org/tool` with 3 pushes and no pull request
- **THEN** the link to `org/tool` keeps its 3 pushes

#### Scenario: Search forbidden
- **WHEN** the pull request search answers 403 without rate-limit signals
- **THEN** the contributions step is skipped, the previous contributor links are kept, and the sync completes

## MODIFIED Requirements

### Requirement: Transient failure handling
The system SHALL repeat a request once, after a short pause, when it times out, loses its connection or gets a GitHub 5xx response without a `Retry-After` header. The repeat SHALL NOT use one of the job's attempts and SHALL also happen when no worker is configured. When the repeat fails too, the system SHALL retry the job with exponential backoff, up to a configured number of attempts. A rate-limited request SHALL NOT be repeated this way. After the attempts are used up, the job SHALL fail with a safe error code. Completed steps SHALL NOT be re-fetched on retry.

#### Scenario: Temporary GitHub outage
- **WHEN** the repositories request returns 502 twice and succeeds in the job's next attempt
- **THEN** the job retries after a backoff delay and completes, with the attempt count reflecting the retry

#### Scenario: Persistent failure
- **WHEN** GitHub keeps returning 503 for every attempt
- **THEN** the job moves to FAILED with error code `github_unavailable` after the configured number of attempts

#### Scenario: Single failed request
- **WHEN** one languages request times out and its repeat succeeds
- **THEN** the sync continues without moving to RETRYING, and its attempt count does not change

### Requirement: Profile README ingestion
A sync SHALL look for the profile README in the repository named after the user's username, owned by the user. If it exists, the system SHALL store its raw content, unchanged except for the cleaning of "Stored GitHub text" and the README size limit ("Response size limit"), and separately from any derived data. A missing profile README SHALL be recorded as absent and SHALL NOT fail the sync. A profile README that GitHub refuses to return for reasons other than a rate limit (a 403 that is not a rate limit, 451, or another non-retryable client error) SHALL record the README step as skipped, SHALL keep the previously stored README and its presence flag, and SHALL NOT fail the sync.

#### Scenario: Profile README present
- **WHEN** the repository `octocat/octocat` has a README containing "## Skills\nPython"
- **THEN** the stored profile README content equals that text exactly and the profile is marked as having a README

#### Scenario: Profile README with a NUL
- **WHEN** the profile README contains "Python" followed by a NUL character and "Go"
- **THEN** the sync completes, and the stored profile README is "PythonGo"

#### Scenario: No profile README
- **WHEN** the user has no `{username}/{username}` repository, or it has no README
- **THEN** the profile is marked as having no README, the sync completes successfully, and the README step reports "not found" rather than an error

#### Scenario: Profile README blocked
- **WHEN** the README request for `octocat/octocat` is answered with 451, and a README was stored by an earlier sync
- **THEN** the README step reports "skipped", the earlier README and its presence flag are kept, and the sync completes

#### Scenario: Very large profile README
- **WHEN** the profile README is 5 MB and the README limit is 200 KB
- **THEN** its first 200 KB are stored, the profile is marked as having a README, and the sync completes
