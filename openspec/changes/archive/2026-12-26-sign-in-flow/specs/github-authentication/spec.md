## ADDED Requirements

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
A session started by GitHub sign-in SHALL end a fixed time after that sign-in. Using the app, starting another sign-in or signing out other devices SHALL NOT extend it.

#### Scenario: Other devices signed out late
- **WHEN** a user signed in 13 days ago, sessions last 14 days, and they sign out other devices
- **THEN** their own session still ends one day later

### Requirement: Sign out other devices
A signed-in user SHALL be able to end all their other sessions (`POST /api/v1/auth/logout-others`, CSRF-protected) while staying signed in on the current one. Their data and GitHub connection SHALL NOT change, and the action SHALL be recorded in the audit trail. For an account that signs in with a password the request SHALL be refused with a 409 and change nothing.

#### Scenario: Other device signed out
- **WHEN** a user signed in on two devices uses this on one of them
- **THEN** the next request from the other device is unauthenticated, the current device stays signed in, and an `other_sessions_ended` entry exists

#### Scenario: Password account
- **WHEN** a staff account with a password sends the request
- **THEN** the answer is 409, and the password still works
