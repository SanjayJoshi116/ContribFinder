## MODIFIED Requirements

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
