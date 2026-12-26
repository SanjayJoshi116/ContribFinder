## ADDED Requirements

### Requirement: Token renewed during a job
When GitHub refuses the user's token during a job, the system SHALL repeat the request once if another valid credential is stored by then or the refused one can be renewed. If the repeated request is refused too, or there is nothing to renew, the job SHALL fail with `github_auth_invalid` as for a revoked token.

#### Scenario: Another job renewed the token
- **WHEN** a sync is running with a token that a keyword search renews meanwhile, and the sync's next request answers 401
- **THEN** the sync repeats that request with the new token and completes

#### Scenario: Access revoked on GitHub
- **WHEN** the user revoked ContribFinder's access on GitHub and a job's request answers 401
- **THEN** the job fails with `github_auth_invalid` after at most one renewal attempt and one repeated request

#### Scenario: Token without expiry
- **WHEN** a request with a token that has no refresh token answers 401 and no other credential is stored
- **THEN** the job fails with `github_auth_invalid` without repeating the request
