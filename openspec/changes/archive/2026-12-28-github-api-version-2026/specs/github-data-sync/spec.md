## ADDED Requirements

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
