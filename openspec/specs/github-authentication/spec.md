# github-authentication Specification

## Purpose

Lets a developer sign in to ContribFinder with their GitHub account, stay signed in through a secure session, sign out, and disconnect GitHub. The GitHub credential stays protected on the server at all times.
## Requirements
### Requirement: Sign in with GitHub
The system SHALL let an unauthenticated user start GitHub authorization. It SHALL redirect them to GitHub with a single-use, unguessable `state` value tied to their browser session. It SHALL request only the minimum permissions needed to read public GitHub data. A browser session SHALL be able to hold several pending `state` values at once, so sign-in started in more than one tab can complete from any of them. Each pending value SHALL expire after a short lifetime, and the number kept per session SHALL be bounded.

#### Scenario: Start authorization
- **WHEN** an unauthenticated user requests `GET /api/v1/auth/github`
- **THEN** the system responds with a redirect to GitHub's authorization page that includes the configured client ID, callback URL and a newly generated `state` value

#### Scenario: Minimum permissions requested
- **WHEN** the authorization redirect is generated
- **THEN** it requests no scopes beyond those needed to read the user's public profile and public repositories

#### Scenario: Sign-in started in two tabs
- **WHEN** the same browser session starts authorization in tab A and then in tab B, and the user completes tab A's authorization first
- **THEN** tab A's callback signs the user in, and tab A's `state` cannot be used again

#### Scenario: Expired pending state
- **WHEN** a callback arrives with a `state` issued to the session longer ago than the pending-state lifetime
- **THEN** the system treats it as a state mismatch and does not contact GitHub's token endpoint

#### Scenario: Bounded pending states
- **WHEN** a session starts authorization more times than the per-session limit without completing any
- **THEN** only the most recent states up to the limit remain valid

### Requirement: Handle the authorization callback
The system SHALL complete sign-in only when the callback's `state` matches the one issued to the same browser session and GitHub successfully exchanges the authorization code. On success it SHALL create the local user and linked GitHub account, or update them if they already exist, keyed by the GitHub user ID. It SHALL then establish an authenticated session and redirect to the frontend. If GitHub's identity response cannot be read (not JSON, missing the user ID, or a login that is missing, empty or not a string), sign-in SHALL fail like any other GitHub error during the callback. When a returning sign-in replaces a stored token with a different one, the system SHALL ask GitHub to revoke the replaced token; a failed revocation SHALL NOT block the sign-in and SHALL be recorded without the token. A deactivated user SHALL NOT be signed in: the system SHALL store nothing, start no sync, ask GitHub to revoke the token it just received, record the refusal in the audit trail and redirect with the `failed` error code. Any unexpected error after the code exchange SHALL end the same way (no session, a recorded failure without any token, the `failed` error code), never a server error page.

#### Scenario: First-time sign-in
- **WHEN** GitHub redirects to `GET /api/v1/auth/github/callback` with a valid code and matching state for a GitHub user ID not seen before
- **THEN** the system creates a user and a linked GitHub account (GitHub ID, username, avatar URL), starts a session and redirects to the frontend's signed-in landing route

#### Scenario: Returning user
- **WHEN** the callback succeeds for a GitHub user ID that already has an account
- **THEN** the system updates the stored username, avatar URL and token on the existing account instead of creating a duplicate user

#### Scenario: Replaced token is revoked
- **WHEN** a returning sign-in receives a token different from the stored one
- **THEN** the system stores the new token and asks GitHub to revoke only the old token, leaving the new one valid

#### Scenario: Revoking the replaced token fails
- **WHEN** GitHub cannot be reached while the replaced token is being revoked
- **THEN** the user is still signed in with the new token, and the failure is logged without any token

#### Scenario: State mismatch or missing
- **WHEN** the callback's `state` is missing, already used, or does not match the session
- **THEN** the system does not sign the user in, does not contact GitHub's token endpoint, and redirects to the frontend with an authentication error code

#### Scenario: User denies authorization
- **WHEN** GitHub redirects to the callback with an `error` parameter (for example `access_denied`)
- **THEN** the system does not create a session and redirects to the frontend with an error code indicating that authorization was cancelled

#### Scenario: GitHub token exchange fails
- **WHEN** the code exchange with GitHub fails or times out
- **THEN** the system does not create a session, records the failure without logging the code or any token, and redirects to the frontend with a retryable error code

#### Scenario: Malformed identity response
- **WHEN** the code exchange succeeds but GitHub's `GET /user` answers 200 with a body that is not JSON, or JSON without the user ID or login
- **THEN** the system does not create a session or store the token, records the failure in the audit trail without any token, and redirects to the frontend with the `failed` authentication error code instead of answering with a server error

#### Scenario: Deactivated user
- **WHEN** the callback succeeds for a GitHub user ID whose user has been deactivated
- **THEN** the system creates no session, stores no token, starts no sync, asks GitHub to revoke the token it received, records a sign-in failure without any token, and redirects with the `failed` error code

#### Scenario: Unexpected error while linking
- **WHEN** storing the account or starting the session fails after a successful code exchange
- **THEN** the system creates no session, records a sign-in failure without any token, and redirects with the `failed` error code instead of answering with a server error

### Requirement: GitHub credential protection
The system SHALL store the GitHub access token encrypted at rest. It SHALL NOT include the token, the authorization code or the client secret in any API response, URL, log entry or error report. As a backstop, log output SHALL mask credential values (access and refresh tokens, client secret, authorization code, OAuth `state`, any `Authorization` header value, and the password inside an address such as `scheme://user:password@host`) whether they appear as query parameters, quoted or unquoted `key=value` pairs, JSON or dictionary entries, or GitHub token strings. Names that only end in `code` or `state`, such as `error_code`, SHALL NOT be masked. Masking SHALL never cause the logging call itself to fail.

#### Scenario: Token is encrypted in storage
- **WHEN** a GitHub account is stored after successful sign-in
- **THEN** the persisted token value is ciphertext that differs from the plaintext token, and the server can decrypt it back to the original

#### Scenario: Token never reaches the client
- **WHEN** any authenticated API endpoint returns user or account data
- **THEN** the response body contains no access token, authorization code or client secret

#### Scenario: Token never logged
- **WHEN** sign-in succeeds or fails and log output is captured
- **THEN** no captured log line contains the access token, authorization code or client secret

#### Scenario: Quoted and structured credential forms
- **WHEN** a log line contains `client_secret='…'`, `access_token="…"`, `{'state': '…'}` or `Authorization: token …` with a value in any format
- **THEN** the captured line shows the key with the value masked

#### Scenario: Malformed log call
- **WHEN** code makes a log call whose arguments do not match its format string
- **THEN** the call returns normally to its caller, and a masked line is still emitted

#### Scenario: Password in an address
- **WHEN** a log line contains `postgres://user:secret@host/db` or `redis://:secret@host:6379/1`
- **THEN** the password is masked, and scheme, user and host stay readable

#### Scenario: Harmless codes
- **WHEN** a log line contains `error_code=rate_limited`, `status_code=404` or `exit_code=1`
- **THEN** the values stay readable, while `code=…`, `state=…`, `code_verifier=…` and `oauth_state=…` are masked

### Requirement: Authenticated session
The system SHALL keep signed-in state in a server-side session identified by an HTTP-only cookie. Sessions SHALL expire after a configured period. The system SHALL provide an endpoint that returns the current user's identity.

#### Scenario: Current user when signed in
- **WHEN** a signed-in user requests `GET /api/v1/auth/me`
- **THEN** the system returns their user ID, GitHub username, display name, avatar URL and whether GitHub is connected

#### Scenario: Current user when signed out
- **WHEN** a request without a valid session hits `GET /api/v1/auth/me`
- **THEN** the system responds with HTTP 401 in the standard error format

#### Scenario: Session cookie attributes
- **WHEN** a session cookie is issued
- **THEN** it is marked HttpOnly and SameSite=Lax, and in production it is also marked Secure

#### Scenario: Session expiry
- **WHEN** a session is older than the configured maximum age
- **THEN** requests with it are treated as unauthenticated

### Requirement: Logout
The system SHALL let a signed-in user end their session. Logout SHALL keep the GitHub connection and stored data.

#### Scenario: Successful logout
- **WHEN** a signed-in user sends `POST /api/v1/auth/logout` with a valid CSRF token
- **THEN** the session is invalidated, later requests with the old cookie are unauthenticated, and the linked GitHub account is kept

### Requirement: Disconnect GitHub
The system SHALL let a signed-in user disconnect GitHub. Disconnect SHALL delete the stored token and GitHub account link at once, delete the user's GitHub-derived data (as defined by GitHub data deletion), keep only the account and its audit trail, and end every session of the user, on every device. It SHALL ask GitHub to revoke the app's authorization in the background, never inside the request; the background revocation SHALL hold the token only encrypted, SHALL be retried on temporary failures and on rate limits (waiting at most the configured maximum retry delay before each retry, however long a wait GitHub asks for), and a final failure SHALL be recorded without the token. The response SHALL say whether a revocation was queued or the user had no GitHub connection.

#### Scenario: Successful disconnect
- **WHEN** a signed-in user sends `POST /api/v1/auth/github/disconnect` with a valid CSRF token
- **THEN** the system deletes the stored token, the GitHub account link and the user's GitHub-derived data, queues the revocation of the authorization, invalidates the session and responds with success and the revocation `queued`

#### Scenario: Other sessions end too
- **WHEN** a user signed in on two devices disconnects GitHub from one of them
- **THEN** later requests from the other device's session are unauthenticated

#### Scenario: GitHub revocation fails
- **WHEN** the background revocation request to GitHub keeps failing or timing out
- **THEN** the local token, GitHub account link and GitHub-derived data are deleted already, the session ended already, and the revocation failure is recorded without the token

#### Scenario: GitHub is slow
- **WHEN** GitHub does not answer while a user disconnects
- **THEN** the disconnect request completes without waiting for GitHub

#### Scenario: Sign in again after disconnect
- **WHEN** a user who disconnected signs in with the same GitHub account again
- **THEN** a GitHub account link is re-created for their existing user, and their data is synced from scratch

#### Scenario: Revocation rate-limited with a long wait
- **WHEN** GitHub answers the background revocation with a rate limit whose reset is an hour away
- **THEN** the revocation is retried after at most the maximum retry delay instead of being recorded as failed

### Requirement: Audit trail for sensitive account actions
The system SHALL record an audit entry for every sign-in, sign-in failure, logout, GitHub disconnect, GitHub data deletion and account deletion. Each entry SHALL hold the user (if known and not deleted), the action, the outcome and a timestamp, and SHALL NOT hold any credential. Audit entries SHALL NOT be added, changed or deleted through the administration interface.

#### Scenario: Disconnect is audited
- **WHEN** a user disconnects GitHub
- **THEN** an audit entry with action `github_disconnect`, the user, the outcome (including whether a revocation was queued) and a timestamp is stored

#### Scenario: Data deletion is audited
- **WHEN** a user deletes their GitHub data
- **THEN** an audit entry with action `github_data_deleted`, the user, the outcome and a timestamp is stored

#### Scenario: Audit entries are read-only for staff
- **WHEN** a staff user opens the audit entries in the administration interface
- **THEN** they can list and view entries but cannot add or delete any

### Requirement: Return path after sign-in
Starting sign-in SHALL accept an optional path of the app to return to. The system SHALL keep it on the server with the pending `state`, SHALL NOT send it to GitHub, and SHALL redirect there after a successful sign-in. Only the app's own signed-in pages SHALL be accepted; any other value SHALL be ignored, and sign-in SHALL end on the normal landing page. A user whose first sync has not completed SHALL also land on the normal page. When sign-in fails after a matching `state`, the redirect to the sign-in page SHALL carry the path again.

#### Scenario: Returned to the page
- **WHEN** a returning user starts sign-in with the path `/app/saved` and completes it
- **THEN** they are redirected to `/app/saved` on the app's own origin

#### Scenario: Foreign address
- **WHEN** sign-in starts with `https://evil.example`, `//evil.example`, `/app\evil` or `/api/v1/auth/me` as the path
- **THEN** sign-in works and ends on the normal landing page

#### Scenario: Two tabs
- **WHEN** one browser starts sign-in from `/app/saved` in one tab and from `/app/search` in another
- **THEN** each tab that completes sign-in returns to its own page

#### Scenario: Cancelled on GitHub
- **WHEN** the user cancels on GitHub after starting from `/app/saved`
- **THEN** the sign-in page shows the cancelled message, and signing in from there returns to `/app/saved`

#### Scenario: First sign-in
- **WHEN** a new user signs in from a link to `/app/recommendations/12`
- **THEN** they land on the normal page, which leads to onboarding

### Requirement: Proof key for the code exchange
Every sign-in SHALL use PKCE with the S256 method and a new verifier of high entropy. The verifier SHALL be kept only on the server with the pending `state`, SHALL be used once, and SHALL NOT appear in any address, response or log entry.

#### Scenario: Challenge and verifier match
- **WHEN** a user signs in
- **THEN** the redirect to GitHub carries an S256 challenge, and the code exchange sends the verifier it was made from

#### Scenario: New for each attempt
- **WHEN** sign-in is started twice
- **THEN** the two challenges differ

### Requirement: Sign-in that fails after a token was issued
When sign-in fails after GitHub issued an access token, the system SHALL revoke that token in the background, and SHALL NOT end the user's authorization or an existing connection.

#### Scenario: Identity request fails
- **WHEN** GitHub issues a token and the request for the user's identity then fails
- **THEN** the user sees the failure, the token's revocation is queued, and an earlier connection of the same user still works

### Requirement: Session length
A session started by GitHub sign-in SHALL end a configured time (default 14 days) after the sign-in or its last renewal. Asking for the current identity, which the app does when it is opened and used, SHALL renew it when the last sign-in or renewal is at least one day old. A renewal SHALL NOT move the end beyond a configured limit (default 90 days) after the sign-in. Starting another sign-in, signing out other devices or any other request SHALL NOT extend a session. A session without a recorded sign-in time SHALL NOT be renewed.

#### Scenario: Other devices signed out late
- **WHEN** a user signed in 13 days ago, sessions last 14 days, and they sign out other devices
- **THEN** their own session still ends one day later

#### Scenario: Used regularly
- **WHEN** a user signed in 10 days ago and opens the app
- **THEN** the session, and its cookie, now end 14 days from now

#### Scenario: Renewed today already
- **WHEN** the session was renewed 3 hours ago and the user opens the app again
- **THEN** nothing is written and the end stays the same

#### Scenario: Limit reached
- **WHEN** a user signed in 85 days ago, has used the app every day and opens it
- **THEN** the session ends 5 days from now

#### Scenario: Not used
- **WHEN** a user signs in and does not open the app for 14 days
- **THEN** the session has ended

### Requirement: Sign out other devices
A signed-in user SHALL be able to end all their other sessions (`POST /api/v1/auth/logout-others`, CSRF-protected) while staying signed in on the current one. Their data and GitHub connection SHALL NOT change, and the action SHALL be recorded in the audit trail. For an account that signs in with a password the request SHALL be refused with a 409 and change nothing.

#### Scenario: Other device signed out
- **WHEN** a user signed in on two devices uses this on one of them
- **THEN** the next request from the other device is unauthenticated, the current device stays signed in, and an `other_sessions_ended` entry exists

#### Scenario: Password account
- **WHEN** a staff account with a password sends the request
- **THEN** the answer is 409, and the password still works

### Requirement: Staff changes to GitHub users
The administration interface SHALL NOT let staff delete a user who signs in with GitHub, one by one or in bulk, and SHALL NOT let them change that user's sign-in name or active state by editing the user. Deactivating and reactivating SHALL be separate actions. Staff accounts that do not sign in with GitHub SHALL keep the normal behaviour.

#### Scenario: Delete refused
- **WHEN** a staff member opens a GitHub user in the administration interface, or selects several users in the list
- **THEN** no way to delete them is offered, and a deletion request sent anyway is refused

#### Scenario: Sign-in name protected
- **WHEN** a staff member submits the user form with another sign-in name for a GitHub user
- **THEN** the name is unchanged, and the user's next sign-in reaches the same account

#### Scenario: Staff account
- **WHEN** a staff member edits a staff account that does not sign in with GitHub
- **THEN** its name and active state can be changed

### Requirement: Deactivating a user
Deactivating a user SHALL cancel their active jobs, delete the stored GitHub credential, ask GitHub in the background to revoke the authorization, and end all their sessions, together or not at all. Their data SHALL be kept, and no periodic work SHALL start for them. Reactivating SHALL allow sign-in again and SHALL NOT restore the credential. Both SHALL be recorded in the audit trail without any credential or network address.

#### Scenario: Deactivated
- **WHEN** a staff member deactivates a user with a running sync
- **THEN** the sync is cancelled, the credential is deleted, its revocation is queued, later requests from the user's sessions are unauthenticated, and an `account_deactivated` entry exists

#### Scenario: Reactivated
- **WHEN** the user is reactivated and signs in with GitHub
- **THEN** they reach their existing account and data with a new credential, and an `account_reactivated` entry exists

#### Scenario: Deactivated during a sign-in
- **WHEN** a staff member deactivates a user whose sign-in is storing a new credential at that moment
- **THEN** no credential is stored afterwards, and the new one's revocation is queued

#### Scenario: No GitHub connection
- **WHEN** a staff member deactivates a user who disconnected GitHub earlier
- **THEN** the user is deactivated and no revocation is queued

### Requirement: Finishing an encryption key rotation
The system SHALL provide an operator command that encrypts every stored GitHub credential with the newest configured key. It SHALL report how many were re-encrypted, how many already used the newest key and how many no configured key can read, and SHALL NOT print any credential or ciphertext. It SHALL NOT overwrite a credential that a sign-in stored meanwhile, and SHALL be safe to run again.

#### Scenario: Rotation finished
- **WHEN** the keys are `new,old`, two credentials use the old key, and the operator runs the command
- **THEN** both can be read with `new` alone, and the report says 2 re-encrypted and 0 unreadable

#### Scenario: Run again
- **WHEN** the operator runs the command a second time
- **THEN** nothing is written, and every credential is reported as already using the newest key

#### Scenario: Unreadable credential
- **WHEN** a stored credential was encrypted with a key that is no longer configured
- **THEN** it is left as it is and counted as unreadable, and the others are still processed

#### Scenario: Sign-in during the run
- **WHEN** a user signs in after the command read their credential and before it writes
- **THEN** the credential from the sign-in stays stored

### Requirement: Only scopes for public profile data
The configured GitHub scopes SHALL be limited to `read:user` and `user:email`; the default SHALL be none. Any other scope SHALL be reported as a configuration error that names it and the allowed ones, and a process with production settings SHALL refuse to start with it.

#### Scenario: Scope for private code
- **WHEN** a process starts with production settings and `GITHUB_OAUTH_SCOPES=repo`
- **THEN** it exits with an error that names `repo` and the allowed scopes

#### Scenario: One allowed and one forbidden scope
- **WHEN** the configured scopes are `read:user` and `public_repo`
- **THEN** the error names `public_repo` only

#### Scenario: Default
- **WHEN** no scopes are configured
- **THEN** no error is reported, and the sign-in requests no scopes

