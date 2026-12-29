## MODIFIED Requirements

### Requirement: Privacy information and data controls in the interface
The system SHALL provide a public privacy page that lists what ContribFinder stores, why, how long it is kept and how to delete it. The list SHALL match what the system actually stores and keeps:
- the GitHub account ID, kept until the account is deleted because it links a returning sign-in to the account;
- the GitHub username, avatar and display name;
- the encrypted GitHub credential;
- profile information and the profile README;
- public repository metadata and README content;
- public contribution information, including the kinds of file (never file names) that merged pull requests changed;
- the derived developer profile;
- the candidate pool with the search queries built from the profile;
- recommendations;
- the latest keyword search and its results, kept until the next search or until the GitHub data is deleted;
- saved and dismissed projects;
- feedback events;
- sync and job history;
- sign-in sessions;
- audit entries, kept after account deletion without any link to the person.

The account page SHALL offer "Delete GitHub data" and "Delete account", each behind a confirmation that says what will be deleted, and SHALL link to the privacy page. Both SHALL be available to every signed-in user, with or without a completed sync. The privacy page SHALL say where to find them.

#### Scenario: Privacy page without signing in
- **WHEN** a visitor opens `/privacy`
- **THEN** the page lists each stored data category, its purpose, its retention and how to delete it

#### Scenario: Retention matches behavior
- **WHEN** a visitor reads the retention of the GitHub account identifier and of audit entries
- **THEN** the page says the account ID is kept until account deletion and that audit entries are kept without any identifying value

#### Scenario: Confirmation required
- **WHEN** the user clicks "Delete account"
- **THEN** nothing is deleted until they confirm in a dialog that describes what will be deleted

#### Scenario: Deleting the account without a sync
- **WHEN** a user who has never completed a sync confirms "Delete account"
- **THEN** the account is deleted and they are signed out
