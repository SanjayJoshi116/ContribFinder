## MODIFIED Requirements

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
