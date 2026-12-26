## MODIFIED Requirements

### Requirement: Delete GitHub-derived data
A signed-in user SHALL be able to delete all GitHub-derived data (`DELETE /api/v1/profile/github-data`, CSRF-protected). The system SHALL first cancel the user's active jobs, then delete: the stored GitHub profile and profile README, the display name taken from GitHub, the user's repository links, the developer profile with its skills, interests and evidence, the candidate pool and discovery records, recommendations and reasons, the keyword search and its results, saved and dismissed repositories, feedback events, the user's job history, and the user's cached GitHub responses. Shared repository data SHALL be deleted when no other user's link, candidate, recommendation, keyword search result, save or dismissal references it. The user account and the GitHub connection SHALL be kept, and the user SHALL be able to sync again from the start. Deletion SHALL be complete when the response is returned, and SHALL stay complete: background work that was running for the user when deletion started SHALL NOT write any of the deleted kinds of data afterwards. The deletion and its audit entry SHALL happen together or not at all.

#### Scenario: Data deleted
- **WHEN** a user with a synced profile, recommendations, saves and feedback deletes their GitHub data
- **THEN** none of that data exists afterwards, the user's display name is empty, the response is 204, and the user is still signed in with GitHub connected

#### Scenario: Shared repository kept for others
- **WHEN** a deleted user's candidate repository is also in another user's pool
- **THEN** the repository and its analysis are kept, and only the deleted user's rows are removed

#### Scenario: Sync again
- **WHEN** a user who deleted their GitHub data opens the dashboard
- **THEN** they are taken to onboarding, where a new sync starts only when they ask for it

#### Scenario: Running job finishes after deletion
- **WHEN** a profile sync, profile analysis, discovery, recommendation or keyword search job is in the middle of a step while the user deletes their GitHub data, and the step finishes afterwards
- **THEN** the step writes nothing, the job ends as cancelled, and the user's GitHub profile, developer profile, repository links, candidates, recommendations and keyword search still do not exist

#### Scenario: Recording the deletion fails
- **WHEN** writing the `github_data_deleted` audit entry fails during a GitHub data deletion
- **THEN** the response is an error, the user's GitHub-derived data still exists, and no `github_data_deleted` entry exists

#### Scenario: Cached response written after deletion
- **WHEN** a sync's GitHub request was in flight while the user deleted their GitHub data, and its response arrives after the deletion committed
- **THEN** the response is not left in the user's GitHub response cache, without waiting for a later purge

#### Scenario: Cache purge fails at deletion
- **WHEN** purging the user's GitHub response cache fails as the deletion commits (a brief cache outage)
- **THEN** the deletion still succeeds, and the purge is tried again in the background until it succeeds or its tries run out; entries left after that expire within the response cache's lifetime

#### Scenario: Repository in another user's search results
- **WHEN** a repository of the deleted user is referenced only by another user's keyword search results
- **THEN** the repository is kept and the other user's results are unchanged

### Requirement: Privacy information and data controls in the interface
The system SHALL provide a public privacy page that lists what ContribFinder stores, why, how long it is kept and how to delete it. The list SHALL match what the system actually stores and keeps:
- the GitHub account ID, kept until the account is deleted because it links a returning sign-in to the account;
- the GitHub username, avatar and display name;
- the encrypted GitHub credential;
- profile information and the profile README;
- public repository metadata and README content;
- public contribution information;
- the derived developer profile;
- the candidate pool with the search queries built from the profile;
- recommendations;
- the latest keyword search and its results, kept until the next search or until the GitHub data is deleted;
- saved and dismissed projects;
- feedback events;
- sync and job history;
- sign-in sessions;
- audit entries, kept after account deletion without any link to the person.

The signed-in dashboard SHALL offer "Delete GitHub data" and "Delete account", each behind a confirmation that says what will be deleted, and SHALL link to the privacy page.

#### Scenario: Privacy page without signing in
- **WHEN** a visitor opens `/privacy`
- **THEN** the page lists each stored data category, its purpose, its retention and how to delete it

#### Scenario: Retention matches behavior
- **WHEN** a visitor reads the retention of the GitHub account identifier and of audit entries
- **THEN** the page says the account ID is kept until account deletion and that audit entries are kept without any identifying value

#### Scenario: Confirmation required
- **WHEN** the user clicks "Delete account"
- **THEN** nothing is deleted until they confirm in a dialog that describes what will be deleted
