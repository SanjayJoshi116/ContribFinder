## ADDED Requirements

### Requirement: Repositories left out of the profile
A signed-in user SHALL be able to choose which of their own non-fork repositories count for their profile. All SHALL count until the user decides otherwise. A repository that is left out SHALL provide no evidence for skills or interests, and SHALL NOT count for the language breakdown, the summary, the experience level or the topics used for discovery searches. It SHALL stay in the user's repository list, marked as left out, and SHALL still never be recommended to them. The choice SHALL survive later syncs as long as the repository stays in the synced set, and SHALL be deleted with the user's GitHub data.

#### Scenario: Tutorial left out
- **WHEN** the only evidence for Angular is the user's repository `me/angular-course`, and the user leaves it out
- **THEN** after the new analysis Angular is not among their skills, and `me/angular-course` is still listed and marked

#### Scenario: Kept over a sync
- **WHEN** the user left out a repository and a later sync completes
- **THEN** the repository is still left out

#### Scenario: Counted again
- **WHEN** the user lets a left-out repository count again
- **THEN** after the new analysis its evidence is back, without a new sync

#### Scenario: Never a candidate
- **WHEN** discovery finds a repository of the user that they left out
- **THEN** it is not added to their pool

### Requirement: Saving the choice of repositories
The system SHALL accept the complete set of left-out repositories in one request (`PUT /api/v1/profile/repositories/excluded`, CSRF-protected) and SHALL store it completely or not at all. A set that contains a repository the user does not own, or a fork, SHALL be rejected with HTTP 400. A changed choice SHALL start one analysis from stored data in the background; when an analysis is already running, the choice SHALL still take effect without another request by the user. An unchanged choice SHALL start nothing.

#### Scenario: Several repositories at once
- **WHEN** the user leaves out 5 repositories and saves
- **THEN** one analysis runs and none of the 5 provides evidence afterwards

#### Scenario: Not the user's repository
- **WHEN** the set contains the id of another user's repository
- **THEN** the response is 400 and the stored choice is unchanged

#### Scenario: Saved during an analysis
- **WHEN** the user saves a choice while an analysis that has already read their data is running
- **THEN** the profile ends up reflecting the saved choice

#### Scenario: Same choice again
- **WHEN** the user saves the choice that is already stored
- **THEN** the response is successful and no job starts
