# github-data-sync Specification

## Purpose

Fetches a signed-in user's public GitHub data (profile, profile README, owned repositories, languages, topics) into ContribFinder. Later profiling and matching stages read it locally instead of calling GitHub on every request.
## Requirements
### Requirement: GitHub profile ingestion
A sync SHALL fetch the authenticated user's GitHub profile and store it: GitHub ID, username, display name, bio, avatar, public repository count and account creation date. Other profile values GitHub returns (such as company, location, website and follower counts) SHALL NOT be stored or returned by the API. Each sync SHALL overwrite values that changed on GitHub. The username and avatar URL shown for the signed-in user SHALL be updated from the same response, so a rename on GitHub is visible after the next sync without signing in again.

#### Scenario: Profile stored after sync
- **WHEN** a sync completes for a user whose GitHub profile has name "The Octocat", bio "Builds tools" and 12 public repositories
- **THEN** the stored GitHub profile for that user shows those values and the time of this sync

#### Scenario: Profile values change on GitHub
- **WHEN** the user's bio changed on GitHub since the previous sync and a new sync completes
- **THEN** the stored bio equals the new value and no duplicate profile record exists

#### Scenario: Username renamed on GitHub
- **WHEN** the user renamed their GitHub account from `octocat` to `octo-cat` and changed their avatar, and a new sync completes
- **THEN** `GET /api/v1/auth/me` returns the username `octo-cat` and the new avatar URL

#### Scenario: Unused values not stored
- **WHEN** a user's GitHub profile has a company, a location and 50 followers, and a sync completes
- **THEN** none of these values is stored, and `GET /api/v1/profile/github` does not contain them

### Requirement: Public repository ingestion
A sync SHALL fetch the user's public repositories that they own. For each it SHALL store: GitHub ID, owner, name, full name, description, URL, default branch, stars, forks, open issue count, primary language, license, fork flag, archived flag, creation date, last update date and last push date. Each repository SHALL be stored once and linked to the user as owner. Repositories that GitHub no longer returns for the user SHALL be unlinked from the user on the next successful sync.

#### Scenario: Owned repositories stored
- **WHEN** a sync completes for a user with 3 public owned repositories, one of which is a fork
- **THEN** 3 repositories are linked to the user, with the fork flagged as a fork

#### Scenario: Repository deleted or made private on GitHub
- **WHEN** a repository linked to the user is no longer returned by GitHub and a new sync completes
- **THEN** the repository is no longer linked to the user

#### Scenario: Per-sync repository cap
- **WHEN** the user owns more public repositories than the configured per-sync cap
- **THEN** only the most recently pushed repositories up to the cap are synced, and the job metadata records that the cap was applied

### Requirement: Repository languages
For each synced repository the system SHALL store its language breakdown (language name and byte count), replacing the previous breakdown on each sync. A repository that no longer exists (404) SHALL get an empty breakdown. A repository whose languages GitHub refuses to return for reasons other than a rate limit (a 403 that is not a rate limit, 451 unavailable for legal reasons, or another non-retryable client error) SHALL keep its previous breakdown, SHALL be recorded in the job metadata as skipped, and SHALL NOT fail the sync. Rate limits and transient failures SHALL be handled as for other sync requests.

#### Scenario: Languages stored
- **WHEN** GitHub reports a repository's languages as Python 7000 bytes and TypeScript 3000 bytes
- **THEN** the repository has exactly those two language entries with those byte counts

#### Scenario: Repository with no detected languages
- **WHEN** GitHub reports no languages for a repository
- **THEN** the repository has no language entries and the sync still completes

#### Scenario: One repository blocked
- **WHEN** one of the user's owned repositories answers its languages request with 451, and its stored languages were Go 5000 bytes
- **THEN** that repository keeps Go 5000 bytes, the job metadata lists it as skipped, the other repositories' languages are stored, and the sync completes

#### Scenario: Rate limit while reading languages
- **WHEN** a languages request is answered with a rate limit
- **THEN** the job is retried as for other rate limits, and the repository is not recorded as skipped

### Requirement: Repository topics
For each synced repository the system SHALL store the topics GitHub reports, replacing the previous topics on each sync. A repository that was removed from storage after the repositories step SHALL be skipped without failing the sync.

#### Scenario: Topics stored
- **WHEN** GitHub reports topics `django` and `rest-api` for a repository
- **THEN** the repository has exactly those two topics

#### Scenario: Repository removed during the sync
- **WHEN** a repository stored by the repositories step is deleted from storage before the topics step runs
- **THEN** the topics of the remaining repositories are stored and the sync completes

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

### Requirement: Complete paginated results
The system SHALL retrieve every page of paginated GitHub list responses, up to a configured page limit per request sequence. It SHALL NOT silently truncate results below that limit.

#### Scenario: Multiple pages of repositories
- **WHEN** GitHub returns the user's repositories across 3 pages
- **THEN** repositories from all 3 pages are stored

#### Scenario: Page limit reached
- **WHEN** a list has more pages than the configured page limit
- **THEN** the system stops at the limit and records in the job metadata that results were truncated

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

### Requirement: Conditional requests
The system SHALL send conditional requests (ETag) for resources it has fetched before. A `304 Not Modified` response SHALL reuse the previously stored data and SHALL NOT be treated as an error. A `304` SHALL keep the stored response usable for another full cache lifetime, so an unchanged resource keeps getting conditional requests. The stored responses only save requests. When they cannot be read or written (for example the cache server is unreachable), the request SHALL be sent without a condition and its result used. The request and the job SHALL NOT fail because of the cache. After such an error the process SHALL skip the stored responses for a configured backoff, so later requests do not each wait for the cache to time out.

#### Scenario: Unchanged repository list
- **WHEN** a second sync requests the repository list and GitHub answers 304 Not Modified
- **THEN** the previously fetched repository list is reused and the sync completes successfully

#### Scenario: Unchanged resource stays conditional
- **WHEN** a resource answered 304 shortly before its stored response would expire, and it is requested again after that original expiry time but within one cache lifetime of the 304
- **THEN** the request is still sent with the stored ETag, and a further 304 reuses the stored data

#### Scenario: Cache unavailable during a job
- **WHEN** a sync or repository analysis requests GitHub data while the response cache cannot be reached
- **THEN** the request is sent without a condition, its result is stored as usual, and the job continues without failing or retrying because of the cache

#### Scenario: Backoff after a cache error
- **WHEN** a request in a process has just failed to reach the response cache, and the same process sends another request within the configured backoff
- **THEN** that request does not try the cache and is sent without a condition

### Requirement: Credential use during sync
Sync SHALL authenticate to GitHub with the user's stored token. The token SHALL NOT appear in job records, job arguments, error messages or logs. If GitHub rejects the token, the user has no connected GitHub account, or the stored token cannot be decrypted with any configured key, the sync SHALL stop without retrying and report that the user must sign in again. Redirects and pagination links SHALL be followed with the token only to the GitHub API's own origin (same scheme, host and port); a redirect or next-page link anywhere else, including plain HTTP or another port on the same host, SHALL NOT be followed and SHALL NOT receive the token.

#### Scenario: Token revoked on GitHub
- **WHEN** GitHub answers a sync request with 401
- **THEN** the job moves to FAILED with error code `github_auth_invalid` and is not retried

#### Scenario: No secrets in job data
- **WHEN** any sync job runs, succeeds or fails
- **THEN** its stored fields, queued task arguments and log output contain no access token

#### Scenario: Encryption key removed
- **WHEN** the key that encrypted the user's stored token is no longer among the configured keys and a sync runs
- **THEN** the job moves to FAILED with error code `github_auth_invalid`, is not retried, and makes no GitHub request

#### Scenario: Redirect to another host
- **WHEN** GitHub answers a request with a redirect whose location is not on the GitHub API host
- **THEN** the redirect is not followed, no request carrying the token is sent to that host, and the request fails as a client error

#### Scenario: Redirect to plain HTTP
- **WHEN** GitHub answers a request with a redirect to `http://` on the GitHub API host
- **THEN** the redirect is not followed, no request carrying the token is sent over plain HTTP, and the request fails as a client error

#### Scenario: Next-page link to plain HTTP
- **WHEN** GitHub answers a listing with a next-page link to `http://` or another port on the GitHub API host
- **THEN** the link is not followed, no request carrying the token is sent there, and the request fails as a client error

### Requirement: Dependency manifest ingestion
A sync SHALL read dependency manifests, at the root and in folders below it, for the user's most recently pushed owned non-fork repositories, up to a configured number of repositories (default 30). The supported manifests are requirements.txt, pyproject.toml, package.json, go.mod, Cargo.toml, pom.xml, build.gradle and build.gradle.kts. For each repository it SHALL read at most a configured number of manifests (default 8), those closest to the root first. Manifests inside configured excluded folders (vendored, generated, example, test, template and documentation folders, and folders whose name starts with a dot) SHALL NOT be read. When GitHub cannot list the whole repository, the sync SHALL read the root manifests only. For each repository the system SHALL store the dependency names found per ecosystem and manifest, replacing the previous set whenever it reads the repository. A repository that was not pushed to since a sync last read it completely SHALL NOT be read again until its dependencies are older than the configured age of dependency data (`REPO_STALE_AFTER`, default 7 days); it SHALL count as read. Dependencies read by anything that reads the root only SHALL NOT count as a complete read. Raw manifest contents SHALL NOT be stored. Manifests larger than a configured size SHALL be skipped. An empty repository, a repository without supported manifests, or a manifest that cannot be fetched (not found or forbidden) SHALL be skipped without failing the sync. A manifest that cannot be parsed, including one nested too deeply to parse, SHALL contribute no dependencies and SHALL NOT fail the sync or any other job that reads it. Rate limits and transient failures SHALL be handled as for other sync requests, and a retried sync SHALL NOT re-read repositories it already finished.

#### Scenario: Manifests stored
- **WHEN** an owned repository has package.json with dependencies `react` and `vite` at its root
- **THEN** the repository's stored dependencies are `react` and `vite` for the npm ecosystem from package.json

#### Scenario: Repository without manifests
- **WHEN** an owned repository has no supported manifest outside excluded folders
- **THEN** it has no stored dependencies and the sync completes

#### Scenario: Repository cap
- **WHEN** the user owns 50 non-fork repositories and the cap is 30
- **THEN** manifests are read only for the 30 most recently pushed, and the job metadata records that the cap was applied

#### Scenario: Forks skipped
- **WHEN** an owned repository is a fork
- **THEN** its manifests are not read

#### Scenario: Deeply nested manifest
- **WHEN** an owned repository's package.json nests arrays 100000 levels deep and its requirements.txt lists `django`
- **THEN** the repository's stored dependencies are `django` from requirements.txt only, and the sync completes

#### Scenario: Monorepo
- **WHEN** an owned repository has `apps/backend/pyproject.toml` listing `django` and `apps/frontend/package.json` listing `react`, and nothing at its root
- **THEN** its stored dependencies are `django` from `apps/backend/pyproject.toml` and `react` from `apps/frontend/package.json`

#### Scenario: Excluded folders
- **WHEN** a repository has manifests in `examples/celery/`, `node_modules/left-pad/` and `tests/project/`
- **THEN** none of them is read

#### Scenario: Many manifests
- **WHEN** a repository has 1 manifest at its root and 20 in folders below, and the limit is 8
- **THEN** the root manifest and the 7 closest to the root are read

#### Scenario: Repository too large to list
- **WHEN** GitHub reports that the file list of a repository is truncated
- **THEN** the manifests at its root are read and the sync completes

#### Scenario: Nothing pushed since the last sync
- **WHEN** a sync read a repository yesterday, and the next sync finds no newer push
- **THEN** no request is made for its files and its stored dependencies stay

#### Scenario: Pushed since the last sync
- **WHEN** a repository was pushed to after a sync read it
- **THEN** the next sync reads its manifests again

### Requirement: External contribution ingestion
A sync SHALL collect the user's public contributions to repositories they do not own:
- merged pull requests authored by the user, up to a configured number;
- public push activity in the public events GitHub provides (the past 30 days).

For the contributed repositories with the most contributions, up to a configured number (default 20), the system SHALL store repository metadata, languages and topics as for owned repositories. It SHALL link them to the user as contributor with the number of merged pull requests and pushes observed, and the time of the latest one. A stored contributor link SHALL outlive GitHub's listing: a link with pushes SHALL be kept when the pushes are no longer listed, and a link with only pull requests SHALL be kept when the search or the list of repositories was cut off by a limit or GitHub marked the search answer as incomplete because it timed out. A link with only pull requests that a complete search no longer finds SHALL be removed. A stored push count SHALL NOT decrease, and counts from different syncs SHALL NOT be added up. Each sync SHALL check whether kept repositories whose stored metadata is older than the configured age (`REPO_STALE_AFTER`, default 12 hours) still exist publicly, up to a configured number and longest unchecked first, and SHALL remove the link of a repository that is gone, private or now owned by the user. A link to a repository that is still observed but cannot be read this time (forbidden, unreadable) SHALL be kept with its previous counts. Contributions observed under two names of one repository (renamed or transferred) SHALL be counted together. Private activity SHALL NOT be requested. If GitHub rejects the contribution search for the user as invalid, the step SHALL be recorded as skipped and the sync SHALL complete. A contributed repository that was renamed or transferred on GitHub SHALL be followed to its current name and stored under it; a repository that cannot be read (not found, forbidden or another non-retryable client error) SHALL be skipped without failing the sync.

#### Scenario: Merged pull requests recorded
- **WHEN** the user has 3 merged pull requests to `pallets/flask` and 1 to `psf/requests`
- **THEN** both repositories are stored with languages and topics, and linked to the user as contributor with 3 and 1 merged pull requests

#### Scenario: Own repositories excluded
- **WHEN** the user has merged pull requests to a repository they own
- **THEN** that repository is not linked as a contributed repository

#### Scenario: Contribution search rejected
- **WHEN** GitHub answers the contribution search with 422
- **THEN** the contributions step is skipped and the sync completes

#### Scenario: Contribution repository cap
- **WHEN** the user contributed to 35 repositories and the cap is 20
- **THEN** only the 20 repositories with the most contributions are stored and linked, and the job metadata records that the cap was applied

#### Scenario: Renamed contributed repository
- **WHEN** the user's merged pull requests point to `old-org/tool`, and GitHub answers requests for it with a 301 redirect to the repository's current API location, `new-org/tool`
- **THEN** the repository is stored as `new-org/tool` with its languages and topics and linked to the user as contributor

#### Scenario: Contributed repository temporarily unreadable
- **WHEN** a repository the user is linked to as contributor is still among their contributions but answers 403 during a sync
- **THEN** the repository is skipped, the sync completes, and the contributor link keeps its previous counts

#### Scenario: Contributions under an old and a new name
- **WHEN** the user has 3 merged pull requests to `old-org/proj` and 2 pushes to `new-org/proj`, which GitHub resolves to the same repository
- **THEN** one contributor link is stored with 3 merged pull requests and 2 pushes

#### Scenario: Push no longer listed
- **WHEN** a sync stored 2 pushes to `org/tool`, and a sync 40 days later finds no event for it
- **THEN** the link to `org/tool` still has 2 pushes and the time of the latest one

#### Scenario: Overlapping pushes
- **WHEN** one sync sees 3 pushes to `org/tool` and the next sees the same 3 and 1 new one
- **THEN** the link has 4 pushes

#### Scenario: Pull requests gone after a complete search
- **WHEN** a link has only pull requests and a complete search no longer returns any for that repository
- **THEN** the link is removed

#### Scenario: Kept repository deleted
- **WHEN** a kept repository answers 404 when it is checked
- **THEN** its contributor link is removed and it no longer provides evidence

#### Scenario: Kept repository read recently
- **WHEN** a kept repository was read an hour ago
- **THEN** the sync makes no request for it and keeps the link

#### Scenario: Search timed out
- **WHEN** links to 40 repositories have only pull requests, and GitHub answers the search with 3 of them, marked as incomplete
- **THEN** all 40 links stay with at least their previous counts, and the sync completes without another search request

### Requirement: Stored GitHub text
Every text value the system receives from GitHub (raw file contents such as READMEs, and every string in a JSON response: names, descriptions, topics, labels, issue titles and bodies, profile fields) SHALL be storable before anything stores it: NUL characters SHALL be removed, and unpaired UTF-16 surrogates (for example from a `\ud800` escape in JSON) SHALL be replaced by U+FFFD. Every other character SHALL be kept unchanged. Text that needed this cleaning SHALL NOT fail the request, the sync, the discovery search or the repository analysis that received it.

#### Scenario: NUL in a README
- **WHEN** a candidate repository's README contains NUL characters
- **THEN** its analysis completes, and the stored README is the same text without the NUL characters

#### Scenario: Unpaired surrogate in an issue
- **WHEN** an issue's body in GitHub's JSON contains the escape `\ud800` followed by `abc`
- **THEN** the issue is stored with U+FFFD in place of the surrogate, and the analysis completes

#### Scenario: NUL in a search result
- **WHEN** a discovery search returns a repository whose description contains the escape `\u0000`
- **THEN** the search stores its results, and that description is stored without the NUL

#### Scenario: Ordinary text unchanged
- **WHEN** a README holds emoji, accented letters and characters outside the Basic Multilingual Plane
- **THEN** it is stored exactly as received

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

### Requirement: GitHub usage recorded per job
Each sync, discovery and keyword search job SHALL record how many GitHub requests it sent, how many were conditional and how many were answered as unchanged, how many were repeated, how many were refused by a rate limit, and the lowest remaining quota GitHub reported per kind of limit. Numbers of several attempts SHALL add up, and a failed job SHALL record them too. Recording SHALL send no additional request and SHALL NOT change the outcome of a job. The record SHALL contain no token, user name, repository name or request path, and SHALL NOT be returned by the API.

#### Scenario: Completed sync
- **WHEN** a sync sends 120 requests, 80 of them conditional, and GitHub answers 60 with 304
- **THEN** its job records 120 requests, 80 conditional and 60 unchanged

#### Scenario: Two attempts
- **WHEN** a sync sends 30 requests, is retried after a rate limit, and sends 90 more
- **THEN** its job records 120 requests and 1 rate-limited request

#### Scenario: Parallel analysis
- **WHEN** a discovery job analyzes repositories in 4 threads
- **THEN** the requests of all threads are in the job's numbers

### Requirement: GitHub usage report
An operator command SHALL report, for all time or the last N days, the recorded GitHub usage per job type: number of jobs, typical and highest request counts, the share of conditional requests answered as unchanged for the user's own and the shared response cache, repeated and rate-limited requests, and the lowest remaining quota. It SHALL print aggregates only, SHALL count jobs without recorded usage separately, and SHALL change no data.

#### Scenario: Report over finished jobs
- **WHEN** the operator runs the report after 3 syncs with 100, 200 and 300 requests
- **THEN** it shows 3 syncs with a median of 200 and a maximum of 300 requests

#### Scenario: Nothing recorded
- **WHEN** no job has recorded usage
- **THEN** the report says so and ends successfully

### Requirement: Pinned GitHub API version
Every request to GitHub's REST API SHALL name one fixed API version that GitHub supports, the same for reading data and for revoking tokens. A stored response SHALL be reused only for the version it was fetched with.

#### Scenario: Version named
- **WHEN** a sync, a discovery run or a token revocation sends a request to GitHub's REST API
- **THEN** the request names the application's API version

#### Scenario: Stored response of another version
- **WHEN** the application moves to a newer API version and requests a resource whose response was stored under the old one
- **THEN** the request is sent without the old ETag and the new response is used

#### Scenario: Issue with an assignee
- **WHEN** GitHub's answer for an issue lists its assignees only in `assignees`
- **THEN** the issue is stored as having an assignee

### Requirement: Changed files of merged pull requests
After storing the contributor links, a sync SHALL read which files the user's merged pull requests to the linked repositories changed, for the pull requests the search returned. Pull requests to forks SHALL NOT be read, since they never count for the profile. It SHALL store only the kinds of file per pull request: the extension, or the known name of a file without one (such as `Dockerfile`). File names, paths and contents SHALL NOT be stored, also not in the response cache.

A pull request whose files were read SHALL NOT be asked for again, also when GitHub's list of its files was incomplete; that SHALL be recorded as not completely known. One sync SHALL read at most a configured number of pull requests (default 50), the newest first within a repository, and a retried sync SHALL continue that count. Pull requests left over SHALL be read by later syncs.

A pull request that cannot be read (not found, forbidden or another non-retryable client error) SHALL stay unread without failing the sync. When GitHub refuses one (403 that is not a rate limit, or 451), the sync SHALL NOT ask for the other pull requests of that project. When GitHub ends the step early, the contributor links and the files already read SHALL be kept. When a complete search no longer returns a pull request, its kinds of file SHALL be removed. They SHALL be deleted together with the contributor link.

#### Scenario: Files read once
- **WHEN** a sync has read the files of the user's 9 merged pull requests, and the next sync finds the same 9 and one new one
- **THEN** the next sync asks GitHub only for the files of the new one

#### Scenario: Only kinds of file are stored
- **WHEN** a merged pull request changed `src/secret_plan.py` and `Dockerfile`
- **THEN** the stored data for it is `py` and `dockerfile`, and holds no file name or path

#### Scenario: More pull requests than the limit
- **WHEN** the user has 120 merged pull requests, none of them read, and the limit is 50
- **THEN** the sync reads 50 and completes, and the next one reads 50 of the remaining 70

#### Scenario: Very large pull request
- **WHEN** GitHub's list of the files of a pull request is longer than the system reads
- **THEN** the pull request is recorded as not completely known and is not asked for again

#### Scenario: Unreadable pull request
- **WHEN** GitHub answers 404 for the files of one pull request
- **THEN** the files of the others are stored, the sync completes, and the next sync asks for that one again

#### Scenario: GitHub limits the requests while files are read
- **WHEN** the contributor links are stored, 10 of 30 pull requests are read, and GitHub then requires a wait above the configured maximum
- **THEN** the links and the 10 are kept, the contributions step is recorded as unfinished, and the profile is built

### Requirement: Private repositories refused
The system SHALL NOT store, analyze or show a repository that GitHub marks as private, whatever the user's token may read. In a list or a search result it SHALL be left out; when it is asked for by name or ID, the answer SHALL be the same as for a repository that does not exist. This holds for the user's own repositories, those they contributed to, search results and a project checked by name, because stored repositories are shared by all users. An answer that does not say whether a repository is private SHALL be an unexpected response, never taken as public nor as a repository that is gone.

#### Scenario: Private project checked by name
- **WHEN** a user checks a project by name and GitHub returns it marked as private
- **THEN** the outcome is `not_found`, and nothing about the project is stored

#### Scenario: Answer without the marking
- **WHEN** GitHub returns a repository without saying whether it is private
- **THEN** the request fails as an unexpected response, and nothing is stored or removed because of it

#### Scenario: Private repository of the user
- **WHEN** GitHub's list of the user's repositories holds one marked as private
- **THEN** the sync stores the others and leaves that one out

