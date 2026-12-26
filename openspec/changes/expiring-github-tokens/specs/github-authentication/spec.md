## ADDED Requirements

### Requirement: Expiring GitHub credentials
When GitHub issues an access token that expires, the system SHALL store the refresh token and both expiry times with it, the refresh token encrypted at rest and protected like the access token. Background work SHALL renew an expired or nearly expired access token before using it, without the user taking part. At most one renewal of a credential SHALL be in progress at a time. A renewed credential SHALL NOT replace one from a newer sign-in, and SHALL NOT be stored after the user disconnected or deleted their account; it SHALL be revoked instead. No HTTP request of the user SHALL wait for a renewal when a worker runs. An access token without an expiry SHALL be used as before.

#### Scenario: Expiring token stored
- **WHEN** GitHub answers the code exchange with an access token valid for 8 hours and a refresh token
- **THEN** both are stored only as ciphertext with their expiry times, and neither appears in any response, log entry or task argument in plain text

#### Scenario: Refresh the next day
- **WHEN** a user signed in 20 hours ago presses Refresh and the refresh token is valid
- **THEN** the sync renews the access token and completes, and the user is not asked to sign in

#### Scenario: Two jobs at once
- **WHEN** two jobs of one user need an expired token at the same moment
- **THEN** GitHub receives one renewal, and both jobs continue with the new token

#### Scenario: Refresh token refused
- **WHEN** the refresh token has expired or GitHub refuses it
- **THEN** the job fails with `github_auth_invalid`, is not retried, and the user is told to sign in again

#### Scenario: GitHub unavailable during a renewal
- **WHEN** the renewal request times out
- **THEN** the job is retried as for other temporary failures

#### Scenario: Sign-in during a renewal
- **WHEN** the user signs in again while a renewal is in progress
- **THEN** the credential from the sign-in stays stored, and the renewed one is revoked

#### Scenario: Disconnect during a renewal
- **WHEN** the user disconnects GitHub while a renewal is in progress
- **THEN** no credential is stored afterwards, and the authorization is revoked

#### Scenario: Token without expiry
- **WHEN** GitHub answers the code exchange without an expiry or refresh token
- **THEN** the token is stored and used as before, and no renewal is attempted

### Requirement: Revoking an expired credential
When the access token to be revoked has expired and its refresh token is still valid, the system SHALL renew it first and then revoke, so that disconnecting GitHub or deleting the account ends the authorization on GitHub. It SHALL do so in the background, holding both tokens only encrypted, and a retry SHALL continue with the renewed token. When the refresh token has expired or is refused, nothing is left to revoke with, and that SHALL be recorded as a failed revocation without any token.

#### Scenario: Disconnect a day after sign-in
- **WHEN** a user whose access token expired disconnects GitHub
- **THEN** the token is renewed in the background, the authorization on GitHub is revoked, and the user's data is deleted without waiting for either

#### Scenario: Revocation fails after the renewal
- **WHEN** the renewal succeeds and the revocation then answers 502
- **THEN** the retry revokes with the renewed token and does not use the old refresh token again

#### Scenario: Refresh token refused
- **WHEN** the user disconnects and GitHub refuses the refresh token
- **THEN** the disconnect has completed, and a failed revocation without any token is recorded
