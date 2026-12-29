## ADDED Requirements

### Requirement: Contributed projects left out of the profile
A signed-in user SHALL be able to see the projects they contributed to and to choose which of them count for their profile. All SHALL count until the user decides otherwise. A project that is left out SHALL provide no evidence for skills or interests and SHALL NOT count for the experience level. It SHALL stay in the list, marked as left out. Leaving it out SHALL NOT change whether it can be recommended, nor the facts shown about the user's contributions to it. The choice SHALL survive later syncs as long as the contribution stays stored, and SHALL be deleted with the user's GitHub data. The privacy page SHALL say that the choice is stored.

#### Scenario: One-time contribution left out
- **WHEN** the only evidence for Go is a merged pull request to `acme/tool`, and the user leaves `acme/tool` out
- **THEN** after the new analysis Go is not among their skills, and `acme/tool` is still listed and marked

#### Scenario: Kept over a sync
- **WHEN** the user left out a contributed project and a later sync finds a new merged pull request there
- **THEN** the project is still left out

#### Scenario: Counted again
- **WHEN** the user lets a left-out project count again
- **THEN** after the new analysis its evidence is back, without a new sync

#### Scenario: Contribution facts stay
- **WHEN** a left-out project is among the user's recommendations
- **THEN** it still says that the user contributed there

### Requirement: Contributed projects API
The system SHALL provide the user's contributed projects from stored data only (`GET /api/v1/profile/contributions`): a paginated list, the most recent contribution first, without forks, each with its name, URL, description, number of merged pull requests and pushes, time of the last contribution, and whether it counts for the profile. It SHALL accept the complete set of left-out contributed projects in one request (`PUT /api/v1/profile/contributions/excluded`, CSRF-protected) and store it completely or not at all. A set with a repository that is not in the list SHALL be rejected with HTTP 400. A changed set SHALL start one analysis from stored data, and SHALL take effect also when an analysis is already running. An unchanged set SHALL start nothing. This choice and the choice of own repositories SHALL NOT change each other.

#### Scenario: Only the user's contributions
- **WHEN** user A requests the list
- **THEN** it holds no project that only user B contributed to, and none of A's own repositories

#### Scenario: Not a contributed project
- **WHEN** the set contains the id of one of the user's own repositories
- **THEN** the response is 400 and the stored choice is unchanged

#### Scenario: Independent choices
- **WHEN** the user has left out an own repository and then saves a set of contributed projects
- **THEN** the own repository is still left out

### Requirement: Contributed projects on the profile page
The profile page SHALL list the user's contributed projects below their repositories, with the same way to choose, save and cancel, and a list name of its own. Without contributed projects the section SHALL NOT be shown.

#### Scenario: Choosing
- **WHEN** the user opens the choice, unchecks a project and saves
- **THEN** the project is marked as left out, and the page follows the new analysis to its end

#### Scenario: Saving fails
- **WHEN** saving the choice fails
- **THEN** the page says so next to the buttons and keeps the user's draft

#### Scenario: No contributions
- **WHEN** no contribution of the user is stored
- **THEN** the page has no section for contributed projects
