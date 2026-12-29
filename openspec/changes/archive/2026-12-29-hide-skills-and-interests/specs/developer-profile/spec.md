## ADDED Requirements

### Requirement: Hidden skills and interests
A signed-in user SHALL be able to hide a detected skill or interest from their profile and to show it again. A hidden skill or interest SHALL NOT be among the profile's skills or interests and SHALL NOT be used for the summary, the experience level, searches (a topic of the user's own repositories that names it included), the ranking or reasons. The choice SHALL survive later analyses and syncs, SHALL apply also when the evidence for the entry grows, and SHALL be deleted with the user's GitHub data. The privacy page SHALL say that it is stored.

#### Scenario: Skill hidden
- **WHEN** the user hides Angular and the new analysis finishes
- **THEN** Angular is not among their skills, no search is made for it, and no new recommendation names it as a reason

#### Scenario: Kept over a sync
- **WHEN** the user hid Angular and a later sync finds another repository that uses it
- **THEN** Angular is still hidden

#### Scenario: Shown again
- **WHEN** the user shows a hidden interest again
- **THEN** after the new analysis it is back with its evidence, without a new sync

#### Scenario: Deleted with the data
- **WHEN** the user deletes their GitHub data and syncs again
- **THEN** nothing is hidden

### Requirement: Saving hidden skills and interests
The profile API SHALL return the hidden skills and interests with their names. The system SHALL accept the complete set in one request (`PUT /api/v1/profile/hidden`, CSRF-protected) and store it completely or not at all. A set with an unknown skill or interest SHALL be rejected with HTTP 400; a user without an analyzed profile SHALL get HTTP 404 with error code `not_analyzed`. A changed set SHALL start one analysis from stored data, and SHALL take effect also when an analysis is already running. An unchanged set SHALL start nothing.

#### Scenario: Unknown entry
- **WHEN** the set names a skill that is not in the catalog
- **THEN** the response is 400 and the stored choice is unchanged

#### Scenario: Saved during an analysis
- **WHEN** the user hides a skill while an analysis that has already read their data is running
- **THEN** the profile ends up without the skill

#### Scenario: Isolation
- **WHEN** user A hides Python
- **THEN** user B's profile is unchanged

### Requirement: Hiding on the profile page
Each skill and interest on the profile page SHALL offer to hide it, in its opened details and with a name that says which entry it hides. The entry SHALL leave the list at once. Hidden entries SHALL be listed by name with a way to show each again; without hidden entries the list SHALL NOT be shown. When saving fails, the entry SHALL be back in its place with an error text.

#### Scenario: Hide and show again
- **WHEN** the user opens Angular and chooses to hide it
- **THEN** it leaves the skills, appears among the hidden entries, and keyboard focus stays on the page near where it was

#### Scenario: Saving fails
- **WHEN** hiding an interest fails
- **THEN** the interest is in the list again, with a text saying that it could not be hidden
