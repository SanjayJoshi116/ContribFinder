## ADDED Requirements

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
